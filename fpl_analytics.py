"""
FPL Analytics Module
Performs data aggregation, crunching, ownership calculations, and trend analysis for mini-leagues.
"""

from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
from concurrent.futures import ThreadPoolExecutor
from fpl_api import FPLApiClient

POSITION_MAP = {1: "GKP", 2: "DEF", 3: "MID", 4: "FWD"}

class FPLMiniLeagueAnalyzer:
    def __init__(self, api_client: Optional[FPLApiClient] = None):
        self.api = api_client or FPLApiClient()
        self.bootstrap = self.api.get_bootstrap_static()
        self._build_lookups()

    def _build_lookups(self):
        """Build quick lookups for players and teams."""
        self.elements = {el["id"]: el for el in self.bootstrap.get("elements", [])}
        self.teams = {t["id"]: t for t in self.bootstrap.get("teams", [])}
        self.events = {ev["id"]: ev for ev in self.bootstrap.get("events", [])}
        self.element_types = {et["id"]: et for et in self.bootstrap.get("element_types", [])}

    def get_player_info(self, element_id: int) -> Dict[str, Any]:
        el = self.elements.get(element_id, {})
        team = self.teams.get(el.get("team", 0), {})
        pos_id = el.get("element_type", 1)
        return {
            "id": element_id,
            "web_name": el.get("web_name", f"Player_{element_id}"),
            "full_name": f"{el.get('first_name', '')} {el.get('second_name', '')}".strip(),
            "team_short": team.get("short_name", "---"),
            "team_name": team.get("name", "---"),
            "position": POSITION_MAP.get(pos_id, "UNK"),
            "now_cost": el.get("now_cost", 0) / 10.0,
            "total_points": el.get("total_points", 0),
            "selected_by_percent": float(el.get("selected_by_percent", 0.0))
        }

    def fetch_full_league_data(
        self, 
        league_id: int, 
        gameweek: Optional[int] = None, 
        max_entries: Optional[int] = None,
        progress_callback = None
    ) -> Dict[str, Any]:
        """
        Fetch and compile complete mini-league data including standings, 
        manager picks for the gameweek, and manager histories.
        """
        if gameweek is None:
            gameweek = self.api.get_current_gameweek()

        league_data = self.api.get_all_league_standings(league_id)
        league_info = league_data.get("league", {})
        standings_results = league_data.get("standings", {}).get("results", [])

        if max_entries:
            standings_results = standings_results[:max_entries]

        total_managers = len(standings_results)
        if total_managers == 0:
            return {
                "league_info": league_info,
                "gameweek": gameweek,
                "managers": [],
                "standings_df": pd.DataFrame(),
                "ownership_df": pd.DataFrame(),
                "captaincy_df": pd.DataFrame(),
                "chips_df": pd.DataFrame(),
                "history_df": pd.DataFrame()
            }

        # Live per-player points for this gameweek (single call, shared across all managers)
        live_points_map = {}
        try:
            live_data = self.api.get_live_event(gameweek)
            live_points_map = {
                el["id"]: el.get("stats", {}).get("total_points", 0)
                for el in live_data.get("elements", [])
            }
        except Exception:
            pass

        # Multi-threaded fetching for manager picks, histories, transfers, and entry profile
        manager_picks_map = {}
        manager_history_map = {}
        manager_transfers_map = {}
        manager_entry_map = {}

        def fetch_manager_details(result):
            entry_id = result["entry"]
            picks = {}
            history = {}
            transfers = []
            entry_info = {}
            try:
                picks = self.api.get_manager_picks(entry_id, gameweek)
            except Exception:
                pass
            try:
                history = self.api.get_manager_history(entry_id)
            except Exception:
                pass
            try:
                transfers = self.api.get_manager_transfers(entry_id)
            except Exception:
                pass
            try:
                entry_info = self.api.get_manager_entry(entry_id)
            except Exception:
                pass
            return entry_id, picks, history, transfers, entry_info

        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = [executor.submit(fetch_manager_details, r) for r in standings_results]
            completed = 0
            for future in futures:
                entry_id, picks, history, transfers, entry_info = future.result()
                manager_picks_map[entry_id] = picks
                manager_history_map[entry_id] = history
                manager_transfers_map[entry_id] = transfers
                manager_entry_map[entry_id] = entry_info
                completed += 1
                if progress_callback:
                    progress_callback(completed, total_managers)

        # Process Standings & Details
        standings_rows = []
        ownership_counter = {}  # element_id: {owned: int, starting: int, captain: int, vc: int, benched: int}
        chips_rows = []
        history_rows = []

        event_obj = self.events.get(gameweek, {})
        is_gw_finished = event_obj.get("finished", False)

        for item in standings_results:
            entry_id = item["entry"]
            picks_data = manager_picks_map.get(entry_id, {})
            history_data = manager_history_map.get(entry_id, {})
            all_transfers = manager_transfers_map.get(entry_id, [])

            picks = picks_data.get("picks", [])
            entry_history = picks_data.get("entry_history", {})
            active_chip = picks_data.get("active_chip", None)

            # Transfers made specifically for this gameweek (in/out player names and points)
            gw_transfers = []
            for t in all_transfers:
                if t.get("event") != gameweek:
                    continue
                in_id = t.get("element_in")
                out_id = t.get("element_out")
                p_out = self.get_player_info(out_id)
                p_in = self.get_player_info(in_id)
                pts_in = live_points_map.get(in_id, 0)
                pts_out = live_points_map.get(out_id, 0)
                net_pts = pts_in - pts_out

                gw_transfers.append({
                    "in_id": in_id,
                    "in_name": p_in["web_name"],
                    "in_team": p_in["team_short"],
                    "in_cost": t.get("element_in_cost", 0) / 10.0,
                    "in_points": pts_in,
                    "out_id": out_id,
                    "out_name": p_out["web_name"],
                    "out_team": p_out["team_short"],
                    "out_cost": t.get("element_out_cost", 0) / 10.0,
                    "out_points": pts_out,
                    "net_points": net_pts,
                    "time": t.get("time")
                })

            # Determine rank movement
            rank = item.get("rank", 0)
            last_rank = item.get("last_rank", rank)
            if last_rank == 0 or rank == last_rank:
                movement = "➖ 0"
            elif rank < last_rank:
                movement = f"🔼 +{last_rank - rank}"
            else:
                movement = f"🔽 -{rank - last_rank}"

            # Captain & Vice Captain
            captain_name = "-"
            vc_name = "-"
            captain_multiplier = 2
            squad_elements = []

            for p in picks:
                elem_id = p.get("element")
                is_cap = p.get("is_captain", False)
                is_vc = p.get("is_vice_captain", False)
                pos = p.get("position", 1)  # 1-11 starting, 12-15 bench
                multiplier = p.get("multiplier", 1)

                p_info = self.get_player_info(elem_id)
                gw_points = live_points_map.get(elem_id, 0)
                squad_elements.append({
                    **p_info,
                    "is_captain": is_cap,
                    "is_vice_captain": is_vc,
                    "position_slot": pos,
                    "multiplier": multiplier,
                    "is_starting": pos <= 11,
                    "event_points": gw_points,
                    "event_points_total": gw_points * multiplier
                })

                if is_cap:
                    captain_name = f"{p_info['web_name']} ({p_info['team_short']})"
                    captain_multiplier = multiplier
                if is_vc:
                    vc_name = f"{p_info['web_name']} ({p_info['team_short']})"

                # Ownership metrics aggregation
                if elem_id not in ownership_counter:
                    ownership_counter[elem_id] = {
                        "info": p_info,
                        "owned_count": 0,
                        "starting_count": 0,
                        "benched_count": 0,
                        "captain_count": 0,
                        "vc_count": 0,
                        "triple_captain_count": 0
                    }
                
                ownership_counter[elem_id]["owned_count"] += 1
                if pos <= 11:
                    ownership_counter[elem_id]["starting_count"] += 1
                else:
                    ownership_counter[elem_id]["benched_count"] += 1
                
                if is_cap:
                    ownership_counter[elem_id]["captain_count"] += 1
                    if multiplier == 3:
                        ownership_counter[elem_id]["triple_captain_count"] += 1
                if is_vc:
                    ownership_counter[elem_id]["vc_count"] += 1

            # Chips used by this manager
            manager_chips = history_data.get("chips", [])
            chips_used_dict = {c["name"]: c["event"] for c in manager_chips}

            entry_info = manager_entry_map.get(entry_id, {})
            hist_current = history_data.get("current", [])
            gw_hist_matches = [g for g in hist_current if g.get("event") == gameweek]

            if entry_info.get("summary_overall_rank"):
                overall_rank_val = entry_info["summary_overall_rank"]
            elif gw_hist_matches and gw_hist_matches[0].get("overall_rank"):
                overall_rank_val = gw_hist_matches[0]["overall_rank"]
            else:
                overall_rank_val = entry_history.get("overall_rank", "-")

            # Calculate live GW Points (gross, matching official FPL display) & Total Points (net after transfer hit)
            transfer_hit = entry_history.get("event_transfers_cost", 0)
            if is_gw_finished and gw_hist_matches:
                gw_pts_val = gw_hist_matches[0].get("points", item.get("event_total", 0))
                total_pts_val = gw_hist_matches[0].get("total_points", item.get("total", 0))
            else:
                squad_live_pts = sum(p["event_points_total"] for p in squad_elements if p["is_starting"] or (active_chip and active_chip.upper() == "BBOOST"))
                gw_pts_val = squad_live_pts
                prev_stats = [g for g in hist_current if g.get("event") == gameweek - 1]
                prev_total = prev_stats[0].get("total_points", 0) if prev_stats else (item.get("total", 0) - item.get("event_total", 0))
                total_pts_val = prev_total + gw_pts_val - transfer_hit

            # Season performance history (keep live GW synced with live points)
            for gw_stat in hist_current:
                is_live_current_row = (not is_gw_finished) and (gw_stat.get("event") == gameweek)
                history_rows.append({
                    "entry_id": entry_id,
                    "manager_name": item.get("player_name"),
                    "team_name": item.get("entry_name"),
                    "gameweek": gw_stat.get("event"),
                    "gw_points": gw_pts_val if is_live_current_row else gw_stat.get("points"),
                    "total_points": total_pts_val if is_live_current_row else gw_stat.get("total_points"),
                    "overall_rank": gw_stat.get("overall_rank"),
                    "gw_rank": gw_stat.get("rank"),
                    "transfers": gw_stat.get("event_transfers"),
                    "transfer_cost": gw_stat.get("event_transfers_cost"),
                    "bench_points": gw_stat.get("points_on_bench"),
                    "team_value": gw_stat.get("value", 0) / 10.0,
                    "bank": gw_stat.get("bank", 0) / 10.0
                })

            chips_rows.append({
                "entry_id": entry_id,
                "Rank": rank,
                "Team Name": item.get("entry_name"),
                "Manager": item.get("player_name"),
                "Active GW Chip": active_chip.upper() if active_chip else "-",
                "Wildcard 1": f"GW{chips_used_dict['wildcard']}" if 'wildcard' in chips_used_dict and chips_used_dict['wildcard'] <= 19 else "-",
                "Wildcard 2": f"GW{chips_used_dict['wildcard']}" if 'wildcard' in chips_used_dict and chips_used_dict['wildcard'] > 19 else "-",
                "Free Hit": f"GW{chips_used_dict['freehit']}" if 'freehit' in chips_used_dict else "-",
                "Triple Captain": f"GW{chips_used_dict['3xc']}" if '3xc' in chips_used_dict else "-",
                "Bench Boost": f"GW{chips_used_dict['bboost']}" if 'bboost' in chips_used_dict else "-",
                "Total Chips Used": len(manager_chips)
            })

            standings_rows.append({
                "Rank": rank,
                "Move": movement,
                "Team Name": item.get("entry_name"),
                "Manager": item.get("player_name"),
                "GW Points": gw_pts_val,
                "Total Points": total_pts_val,
                "Overall Rank": overall_rank_val,
                "Captain": captain_name,
                "Vice Captain": vc_name,
                "Active Chip": active_chip.upper() if active_chip else "-",
                "Transfers": entry_history.get("event_transfers", 0),
                "Transfer Cost": transfer_hit,
                "Bench Points": entry_history.get("points_on_bench", 0),
                "Team Value (£m)": entry_history.get("value", 0) / 10.0,
                "Bank (£m)": entry_history.get("bank", 0) / 10.0,
                "entry_id": entry_id,
                "squad": squad_elements,
                "gw_transfers": gw_transfers,
                "_last_rank": last_rank,
                "_fpl_rank_sort": item.get("rank_sort", rank)
            })

        # If live gameweek, re-sort and calculate live ranks (preserve FPL official tie-breaker via rank_sort)
        if not is_gw_finished and standings_rows:
            standings_rows.sort(key=lambda r: (-r["Total Points"], r.get("_fpl_rank_sort", 999999), -r["GW Points"]))
            for idx, r in enumerate(standings_rows, 1):
                prev_r = r.get("_last_rank", idx)
                r["Rank"] = idx
                if prev_r == 0 or idx == prev_r:
                    r["Move"] = "➖ 0"
                elif idx < prev_r:
                    r["Move"] = f"🔼 +{prev_r - idx}"
                else:
                    r["Move"] = f"🔽 -{idx - prev_r}"

        # Build DataFrames
        standings_df = pd.DataFrame(standings_rows)
        chips_df = pd.DataFrame(chips_rows)
        history_df = pd.DataFrame(history_rows)

        # Build Ownership DataFrame
        ownership_rows = []
        for elem_id, data in ownership_counter.items():
            info = data["info"]
            owned = data["owned_count"]
            starts = data["starting_count"]
            caps = data["captain_count"]
            tc = data["triple_captain_count"]
            
            # Effective Ownership (EO): (starts + captains + tc_extra) / total_managers * 100
            effective_owners = starts + caps + tc
            eo_pct = round((effective_owners / total_managers) * 100, 1)
            own_pct = round((owned / total_managers) * 100, 1)
            cap_pct = round((caps / total_managers) * 100, 1)

            ownership_rows.append({
                "Player": info["web_name"],
                "Team": info["team_short"],
                "Pos": info["position"],
                "Cost (£m)": info["now_cost"],
                "League Own %": own_pct,
                "Effective Own % (EO)": eo_pct,
                "Starting Count": starts,
                "Bench Count": data["benched_count"],
                "Captain Count": caps,
                "Triple Captain": tc,
                "FPL Overall Own %": info["selected_by_percent"],
                "Total Pts": info["total_points"]
            })

        ownership_df = pd.DataFrame(ownership_rows)
        if not ownership_df.empty:
            ownership_df = ownership_df.sort_values(by=["Effective Own % (EO)", "League Own %"], ascending=[False, False]).reset_index(drop=True)

        # Build Captaincy Summary DataFrame
        if not standings_df.empty:
            cap_counts = standings_df["Captain"].value_counts().reset_index()
            cap_counts.columns = ["Captain", "Count"]
            cap_counts["% of League"] = (cap_counts["Count"] / total_managers * 100).round(1)
            captaincy_df = cap_counts
        else:
            captaincy_df = pd.DataFrame()

        # Build League Transfer Market Data
        league_transfers_list = []
        transfers_in_counter = {}
        transfers_out_counter = {}

        for row in standings_rows:
            mgr_name = row["Manager"]
            team_name = row["Team Name"]
            entry_id = row["entry_id"]
            transfers = row.get("gw_transfers", [])
            hit_cost = row.get("Transfer Cost", 0)

            for t in transfers:
                p_in_label = f"{t['in_name']} ({t['in_team']})"
                p_out_label = f"{t['out_name']} ({t['out_team']})"

                transfers_in_counter[p_in_label] = transfers_in_counter.get(p_in_label, 0) + 1
                transfers_out_counter[p_out_label] = transfers_out_counter.get(p_out_label, 0) + 1

                league_transfers_list.append({
                    "Manager": mgr_name,
                    "Team Name": team_name,
                    "entry_id": entry_id,
                    "Rank": row["Rank"],
                    "Player In": p_in_label,
                    "In Pos": self.get_player_info(t["in_id"])["position"],
                    "In Price": t["in_cost"],
                    "In Pts": t["in_points"],
                    "Player Out": p_out_label,
                    "Out Pos": self.get_player_info(t["out_id"])["position"],
                    "Out Price": t["out_cost"],
                    "Out Pts": t["out_points"],
                    "Net Gain": t["net_points"],
                    "Transfer Cost": hit_cost
                })

        transfers_df = pd.DataFrame(league_transfers_list)
        if not transfers_df.empty:
            transfers_df = transfers_df.sort_values(by=["Net Gain", "In Pts"], ascending=[False, False]).reset_index(drop=True)

        top_in_df = pd.DataFrame([
            {"Player": k, "Transfers IN": v, "% of League": round(v / total_managers * 100, 1)}
            for k, v in sorted(transfers_in_counter.items(), key=lambda x: x[1], reverse=True)
        ])

        top_out_df = pd.DataFrame([
            {"Player": k, "Transfers OUT": v, "% of League": round(v / total_managers * 100, 1)}
            for k, v in sorted(transfers_out_counter.items(), key=lambda x: x[1], reverse=True)
        ])

        # Build Weekly Winners DataFrame
        weekly_winners_list = []
        if not history_df.empty:
            all_gws = sorted(history_df["gameweek"].unique())
            for gw_num in all_gws:
                gw_df = history_df[history_df["gameweek"] == gw_num]
                if gw_df.empty:
                    continue
                max_score = gw_df["gw_points"].max()
                top_managers = gw_df[gw_df["gw_points"] == max_score]
                avg_score = round(gw_df["gw_points"].mean(), 1)
                winners_names = " & ".join([f"{r['team_name']} ({r['manager_name']})" for _, r in top_managers.iterrows()])
                is_fin = self.events.get(gw_num, {}).get("finished", False)
                status_label = "✅ Selesai" if is_fin else "🔥 Live GW"
                
                weekly_winners_list.append({
                    "Gameweek": f"GW {gw_num}",
                    "Top Scorer (Tim & Manajer)": winners_names,
                    "Skor Tertinggi": max_score,
                    "Rata-Rata Liga": avg_score,
                    "Selisih vs Rata-Rata": f"+{max_score - avg_score:.1f} pts",
                    "Jumlah Pemenang": len(top_managers),
                    "Status": status_label,
                    "_gw_num": gw_num
                })
        weekly_winners_df = pd.DataFrame(weekly_winners_list)

        return {
            "league_info": league_info,
            "gameweek": gameweek,
            "total_managers": total_managers,
            "standings_df": standings_df,
            "ownership_df": ownership_df,
            "captaincy_df": captaincy_df,
            "chips_df": chips_df,
            "history_df": history_df,
            "transfers_df": transfers_df,
            "top_transfers_in_df": top_in_df,
            "top_transfers_out_df": top_out_df,
            "weekly_winners_df": weekly_winners_df,
            "raw_standings": standings_rows
        }
