import random
import pprint
import json

# --- 參數集中管理 ---
SIMULATION_CONFIG = {
    "SECONDS_PER_QUARTER": 12 * 60,
    "TOTAL_QUARTERS": 4,
    "AVG_POSSESSION_SECONDS_MIN": 11,
    "AVG_POSSESSION_SECONDS_MAX": 16,
    "EVENT_WEIGHTS": {
        "SHOT": 0.71,
        "FOUL": 0.19,
        "TURNOVER": 0.1,
    },
    "SHOT_TYPE_WEIGHTS": {
        "2PT": 0.65,
        "3PT": 0.35,
    },
    "BASE_PROBABILITY": {
        "2PT": 0.53,
        "3PT": 0.38,
        "FT": 0.85,
    },
    "RATING_IMPACT_FACTOR": 0.003,
    "ASSIST_PROBABILITY": 0.5,
    "GAME_PERFORMANCE_VARIANCE": 0.04,
    "BLOCK_PROBABILITY": 0.05  # 新增：每次投籃有 5% 的基礎機率被挑戰封阻
}

# --- 中英翻譯字典 ---
EVENT_TYPE_TRANSLATIONS = {
    "Shot": "投籃",
    "Rebound": "籃板",
    "Foul": "犯規",
    "Free Throw": "罰球",
    "Turnover": "失誤",
    "Block": "封阻",          # 新增
    "Substitution": "換人"  # 新增
}


def simulate_game(team1_name, team1_data, team2_name, team2_data, seed=None):
    """
    模擬一場包含球員輪替和封阻的籃球比賽 Play-by-Play 過程。
    """
    if seed is not None:
        random.seed(seed)

    # 驗證球隊設定
    def _check_team(team):
        if sum(p["Start"] for p in team.values()) != 5:
            raise ValueError("每隊必須剛好有 5 位先發球員。")
    _check_team(team1_data)
    _check_team(team2_data)

    # 初始化比賽狀態
    team_names = [team1_name, team2_name]
    teams_data = {team1_name: team1_data, team2_name: team2_data}
    players = {**team1_data, **team2_data}
    score = {team1_name: 0, team2_name: 0}
    fouls = {p: 0 for p in players}
    plays = []
    
    # 初始化場上球員和上場時間追蹤器
    on_court = {
        team1_name: [p for p, info in team1_data.items() if info["Start"]],
        team2_name: [p for p, info in team2_data.items() if info["Start"]],
    }
    player_time_played = {p: 0 for p in players}

    game_perf_mod = random.uniform(
        -SIMULATION_CONFIG["GAME_PERFORMANCE_VARIANCE"],
        SIMULATION_CONFIG["GAME_PERFORMANCE_VARIANCE"]
    )

    # 模擬每一節
    for q in range(1, SIMULATION_CONFIG["TOTAL_QUARTERS"] + 1):
        # 在第 2, 3, 4 節開始前，更新上場時間並執行輪替
        if q > 1:
            _update_playing_time(player_time_played, on_court, SIMULATION_CONFIG["SECONDS_PER_QUARTER"])
            _manage_substitutions(plays, on_court, teams_data, player_time_played, score)

        quarter_time_left = SIMULATION_CONFIG["SECONDS_PER_QUARTER"]
        plays.append({
            "time": "12:00",
            "description_cn": f"第 {q} 節開始", "description_en": f"Start of Q{q}",
            "current_score": score.copy()
        })
        team_fouls = {team1_name: 0, team2_name: 0}

        while quarter_time_left > 0:
            possession_time = random.randint(
                SIMULATION_CONFIG["AVG_POSSESSION_SECONDS_MIN"],
                SIMULATION_CONFIG["AVG_POSSESSION_SECONDS_MAX"]
            )
            time_elapsed = min(possession_time, quarter_time_left)
            quarter_time_left -= time_elapsed
            
            time_str = f"{quarter_time_left // 60:02d}:{quarter_time_left % 60:02d}"

            offense_team_name = random.choice(team_names)
            defense_team_name = team2_name if offense_team_name == team1_name else team1_name
            
            event_type = random.choices(list(SIMULATION_CONFIG["EVENT_WEIGHTS"].keys()), weights=list(SIMULATION_CONFIG["EVENT_WEIGHTS"].values()), k=1)[0]
            
            # 處理事件
            if event_type == "SHOT":
                _handle_shot(plays, score, on_court, offense_team_name, defense_team_name, players, time_str, game_perf_mod)
            elif event_type == "FOUL":
                _handle_foul(plays, score, fouls, team_fouls, on_court, offense_team_name, defense_team_name, time_str, game_perf_mod)
            elif event_type == "TURNOVER":
                _handle_turnover(plays, score, on_court, offense_team_name, defense_team_name, time_str)

        plays.append({
            "time": "00:00",
            "description_cn": f"第 {q} 節結束", "description_en": f"End of Q{q}",
            "current_score": score.copy()
        })
    
    # 更新最後一節的上場時間
    _update_playing_time(player_time_played, on_court, SIMULATION_CONFIG["SECONDS_PER_QUARTER"])

    return {
        "team_names": {"home": team1_name, "away": team2_name},
        "final_score": score,
        "player_stats": {"minutes_played": {p: round(t / 60, 1) for p, t in player_time_played.items()}},
        "plays": plays
    }

# --- [新功能] 輪替與時間管理輔助函式 ---

def _update_playing_time(player_time_played, on_court, seconds_played):
    """更新在場球員的上場時間"""
    for team_players in on_court.values():
        for player in team_players:
            player_time_played[player] += seconds_played

def _manage_substitutions(plays, on_court, teams_data, player_time_played, current_score):
    """根據上場時間目標，管理球員輪替"""
    for team_name, team_roster in teams_data.items():
        on_court_players = on_court[team_name]
        bench_players = [p for p in team_roster.keys() if p not in on_court_players]

        # 找出需要休息的球員 (已上場時間 > 目標時間)
        players_to_sub_out = [p for p in on_court_players if player_time_played[p] / 60 > team_roster[p]["Playing time"]]
        
        # 找出可以上場的球員 (已上場時間 < 目標時間)
        players_to_sub_in = [p for p in bench_players if player_time_played[p] / 60 < team_roster[p]["Playing time"]]

        # 隨機打亂順序，避免每次都換同樣的人
        random.shuffle(players_to_sub_out)
        random.shuffle(players_to_sub_in)

        # 執行換人
        num_to_sub = min(len(players_to_sub_out), len(players_to_sub_in))
        for i in range(num_to_sub):
            player_out = players_to_sub_out[i]
            player_in = players_to_sub_in[i]

            # 更新在場球員名單
            on_court[team_name].remove(player_out)
            on_court[team_name].append(player_in)

            # 記錄換人事件
            plays.append({
                "time": "12:00", # 節間換人
                "type_en": "Substitution", "type_cn": EVENT_TYPE_TRANSLATIONS["Substitution"],
                "team": team_name,
                "player_out": player_out,
                "player_in": player_in,
                "description_cn": f"{team_name} 換人：{player_in} 換下 {player_out}。",
                "description_en": f"Substitution for {team_name}: {player_in} replaces {player_out}.",
                "current_score": current_score.copy()
            })

# --- 事件處理輔助函式 (已更新) ---

# --- 輔助函式 (Helper Functions) ---

def _handle_shot(plays, score, on_court, offense_team_name, defense_team_name, players, time_str, game_perf_mod):
    shooter = random.choice(on_court[offense_team_name])
    
    # [修正] 將 shot_type 的決定移到最前面，確保它總是存在
    shot_type = random.choices(list(SIMULATION_CONFIG["SHOT_TYPE_WEIGHTS"].keys()), weights=list(SIMULATION_CONFIG["SHOT_TYPE_WEIGHTS"].values()), k=1)[0]

    is_blocked = False
    # 決定是否被封阻
    if random.random() < SIMULATION_CONFIG["BLOCK_PROBABILITY"]:
        is_blocked = True
        def_players = on_court[defense_team_name]
        blocker_weights = [players[p]["OVR"] for p in def_players]
        blocker = random.choices(def_players, weights=blocker_weights, k=1)[0]
        
        plays.append({
            "time": time_str,
            "type_en": "Block", "type_cn": EVENT_TYPE_TRANSLATIONS["Block"],
            "team": defense_team_name, "player": blocker, "victim": shooter,
            "description_cn": f"{shooter} 的 {shot_type} 投籃被 {blocker} 封阻了！",
            "description_en": f"{shot_type} shot by {shooter} blocked by {blocker}!",
            "current_score": score.copy()
        })

    # 判斷是否命中（被封阻的球必定不進）
    if is_blocked:
        made = False
    else:
        rating = players[shooter]["OVR"]
        base_prob = SIMULATION_CONFIG["BASE_PROBABILITY"][shot_type]
        make_prob = base_prob + (rating - 80) * SIMULATION_CONFIG["RATING_IMPACT_FACTOR"] + game_perf_mod
        made = random.random() < make_prob

    result_cn = "命中" if made else "未中"
    result_en = "made" if made else "missed"

    # 建立投籃事件的字典
    play = {
        "time": time_str, "type_en": "Shot", "type_cn": EVENT_TYPE_TRANSLATIONS["Shot"],
        "team": offense_team_name, "player": shooter, "shot_type": shot_type,
        "result": result_en
    }

    if made:
        points = 2 if shot_type == "2PT" else 3
        score[offense_team_name] += points
        play["description_cn"] = f"{shooter} {shot_type} {result_cn}！"
        play["description_en"] = f"{shooter} {result_en} {shot_type} shot."
        if random.random() < SIMULATION_CONFIG["ASSIST_PROBABILITY"]:
            possible_assisters = [p for p in on_court[offense_team_name] if p != shooter]
            if possible_assisters:
                assister = random.choice(possible_assisters)
                play["assist_by"] = assister
                play["description_cn"] += f" (助攻: {assister})"
                play["description_en"] += f" (assist by {assister})"
        
        play["current_score"] = score.copy()
        plays.append(play)
    else:
        # 只有在「沒有被封阻」的情況下，才記錄為一次普通的"投籃未中"事件
        # 因為被封阻的事件已經由 Block 事件記錄了
        if not is_blocked:
            play["description_cn"] = f"{shooter} {shot_type} {result_cn}。"
            play["description_en"] = f"{shooter} {result_en} {shot_type} shot."
            play["current_score"] = score.copy()
            plays.append(play)

        # 投籃不進或被封阻後，都要搶籃板
        all_on_court = on_court[offense_team_name] + on_court[defense_team_name]
        rebounder = random.choice(all_on_court)
        rebound_team = defense_team_name if rebounder in on_court[defense_team_name] else offense_team_name
        rebound_type_cn = "防守籃板" if rebound_team == defense_team_name else "進攻籃板"
        rebound_type_en = "defensive rebound" if rebound_team == defense_team_name else "offensive rebound"
        
        rebound_play = {
            "time": time_str, "type_en": "Rebound", "type_cn": EVENT_TYPE_TRANSLATIONS["Rebound"],
            "team": rebound_team, "player": rebounder, "rebound_type": rebound_type_en,
            "description_cn": f"{rebounder} 搶下 {rebound_type_cn}。",
            "description_en": f"{rebound_type_en} by {rebounder}.",
            "current_score": score.copy()
        }
        plays.append(rebound_play)

def _handle_foul(plays, score, fouls, team_fouls, on_court, offense_team_name, defense_team_name, time_str, game_perf_mod):
    fouler = random.choice(on_court[defense_team_name])
    victim = random.choice(on_court[offense_team_name])
    fouls[fouler] += 1
    team_fouls[defense_team_name] += 1
    play = {
        "time": time_str, "type_en": "Foul", "type_cn": EVENT_TYPE_TRANSLATIONS["Foul"],
        "team": defense_team_name, "committer": fouler, "victim": victim,
        "description_cn": f"{fouler} 對 {victim} 犯規。",
        "description_en": f"Foul committed by {fouler} on {victim}.",
        "current_score": score.copy()
    }
    plays.append(play)
    
    ft_attempts = 2
    if team_fouls[defense_team_name] < 5:
        is_shooting_foul = random.random() < 0.5
        if is_shooting_foul:
            shot_type = random.choices(["2PT", "3PT"], [0.8, 0.2])[0]
            ft_attempts = 3 if shot_type == "3PT" else 2
        else: ft_attempts = 0
    
    if ft_attempts > 0:
        plays.append({
            "time": time_str,
            "description_cn": f"{victim} 獲得 {ft_attempts} 次罰球機會。",
            "description_en": f"{victim} to shoot {ft_attempts} free throws.",
            "current_score": score.copy()
        })
        for i in range(ft_attempts):
            made = random.random() < (SIMULATION_CONFIG["BASE_PROBABILITY"]["FT"] + game_perf_mod)
            if made: score[offense_team_name] += 1
            result_cn, result_en = ("命中", "made") if made else ("未中", "missed")
            ft_play = {
                "time": time_str, "type_en": "Free Throw", "type_cn": EVENT_TYPE_TRANSLATIONS["Free Throw"],
                "team": offense_team_name, "player": victim, "result": result_en,
                "description_cn": f"罰球第 {i+1} 球... {result_cn}",
                "description_en": f"Free throw {i+1} of {ft_attempts}... {result_en}",
                "current_score": score.copy()
            }
            plays.append(ft_play)

def _handle_turnover(plays, score, on_court, offense_team_name, defense_team_name, time_str):
    turnover_player = random.choice(on_court[offense_team_name])
    stealer = random.choice(on_court[defense_team_name])
    play = {
        "time": time_str, "type_en": "Turnover", "type_cn": EVENT_TYPE_TRANSLATIONS["Turnover"],
        "team": offense_team_name, "player": turnover_player, "stolen_by": stealer,
        "description_cn": f"{turnover_player} 發生失誤，球被 {stealer} 抄截！",
        "description_en": f"Turnover by {turnover_player} (stolen by {stealer}).",
        "current_score": score.copy()
    }
    plays.append(play)

# --- Play-by-Play Log 產生函式 ---
def generate_play_by_play_log(game_data):
    log_lines = []
    team1_name = game_data["team_names"]["home"]
    team2_name = game_data["team_names"]["away"]

    log_lines.append("="*50 + f"\n比賽開始: {team1_name} vs. {team2_name}\n" + "="*50)

    for play in game_data["plays"]:
        time = play.get("time", "")
        description = play.get("description_cn", "一個未知的事件發生了。")
        score_data = play.get("current_score")
        score_str = f"{team1_name} {score_data[team1_name]} - {score_data[team2_name]} {team2_name}" if score_data else ""
        log_lines.append(f"[{time}] [{score_str}] {description}")

    final_score = game_data["final_score"]
    log_lines.append("="*50 + f"\n比賽結束！最終比分: {team1_name} {final_score[team1_name]} - {final_score[team2_name]} {team2_name}\n" + "="*50)
    
    return "\n".join(log_lines)



