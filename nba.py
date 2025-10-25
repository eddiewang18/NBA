from nba_play import *

team1_roster = {
    "Jalen Brunson": {"OVR": 93, "Start": True, "Playing time": 36},
    "Josh Hart": {"OVR": 80, "Start": True, "Playing time": 30},
    "OG Anunoby": {"OVR": 85, "Start": True, "Playing time": 34},
    "Mikal Bridges": {"OVR": 84, "Start": True, "Playing time": 32},
    "Karl-Anthony Towns": {"OVR": 92, "Start": True, "Playing time": 34},
    "Mitchell Robinson": {"OVR": 82, "Start": False, "Playing time": 14},
    "Miles McBride": {"OVR": 76, "Start": False, "Playing time": 12},
    "Jordan Clarkson": {"OVR": 78, "Start": False, "Playing time": 28},
    "Guerschon Yabusele":{"OVR": 77, "Start": False, "Playing time": 20},
}

team2_roster = {
    "Nikola Jokic": {"OVR": 98, "Start": True, "Playing time": 36},
    "Jamal Murray": {"OVR": 86, "Start": True, "Playing time": 34},
    "Cameron Johnson": {"OVR": 83, "Start": True, "Playing time": 30},
    "Aaron Gordon": {"OVR": 82, "Start": True, "Playing time": 32},
    "Christian Braun": {"OVR": 80, "Start": True, "Playing time": 22},
    "Bruce Brown": {"OVR": 76, "Start": False, "Playing time": 26},
    "Tim Hardaway Jr.": {"OVR": 79, "Start": False, "Playing time": 18},
    "Jonas Valanciunas":{"OVR": 78, "Start": False, "Playing time": 12},
    "Peyton Watson":{"OVR": 75, "Start": False, "Playing time": 30},
}

# --- 主程式執行與檔案匯出 ---
team1_name = "紐約尼克"
team2_name = "丹佛金塊"

print("--- 正在執行比賽模擬... ---")
game_data = simulate_game(team1_name, team1_roster, team2_name, team2_roster)
print("--- 模擬完成！ ---")

json_filename = "game_simulation_data.json"
print(f"--- 正在將詳細比賽資料匯出至 {json_filename}... ---")
with open(json_filename, 'w', encoding='utf-8') as f:
    json.dump(game_data, f, ensure_ascii=False, indent=4)
print(f"--- {json_filename} 匯出成功！ ---")

log_filename = "game_play_by_play.log"
print(f"--- 正在產生 Play-by-Play Log 並匯出至 {log_filename}... ---")
log_content = generate_play_by_play_log(game_data)
with open(log_filename, 'w', encoding='utf-8') as f:
    f.write(log_content)
print(f"--- {log_filename} 匯出成功！ ---")

# --- 在終端機印出最終結果摘要 (已更新) ---
print("\n" + "="*20 + " 比賽結果摘要 " + "="*20)
print("\n最終比分:")
pprint.pprint(game_data["final_score"])
print("\n球員數據:")
pprint.pprint(game_data["player_stats"])
print(f"\n詳細 Play-by-Play 已儲存至 {log_filename}")
print(f"完整模擬資料已儲存至 {json_filename}")
print("="*54)

print(f"====================code test========================")
box_score = {}

def add_player_to_box_score(player:str,team_box_score:dict):
    team_box_score[player]={
        "MIN":game_data["player_stats"]["minutes_played"][player],
        "FGM":0,
        "FGA":0,
        "FG%":0,
        "3PA":0,
        "3PM":0,
        "3P%":0,
        "FTM":0,
        "FTA":0,
        "FT%":0,
        "ORDEB":0,
        "DREB":0,
        "REB":0,
        "AST":0,
        "STL":0,
        "BLK":0,
        "TO":0,
        "PF":0,
        "PTS":0,
        "+/-":0
    }    
    

for k,v in game_data["team_names"].items():
    if v not in box_score:
        box_score[v]={}

for row in game_data["plays"]:
    if "type_en" in row:
        # print(f"\nrow=>{row}")
        basketball_event = row["type_en"]
        team = row['team']
        team_box_score = box_score[team]
        # 籃球事件

        if basketball_event in ("Shot","Rebound","Free Throw"):
            player = row['player']
            if player not in team_box_score:
                add_player_to_box_score(player,team_box_score)  

            player_box_score = team_box_score[player]
            
            if basketball_event == "Shot":    
                shot_type = row['shot_type']
                result = row['result']
                if result == "made":
                    if shot_type == "2PT":
                        player_box_score["FGA"]+=1
                        player_box_score["FGM"]+=1
                        player_box_score["PTS"]+=2
                        # 如果這個進球是被助攻的
                        if "assist_by" in row:
                            assist_by = row['assist_by']
                            if assist_by not in team_box_score:
                                add_player_to_box_score(assist_by,team_box_score)
                            team_box_score[assist_by]['AST']+=1
                    elif shot_type == "3PT":
                        player_box_score["FGA"]+=1
                        player_box_score["FGM"]+=1
                        player_box_score["3PM"]+=1
                        player_box_score["3PA"]+=1
                        player_box_score["PTS"]+=3
                        # 如果這個進球是被助攻的
                        if "assist_by" in row:
                            assist_by = row['assist_by']
                            if assist_by not in team_box_score:
                                add_player_to_box_score(assist_by,team_box_score)
                            team_box_score[assist_by]['AST']+=1
                elif result == "missed":
                    if shot_type == "2PT":
                        player_box_score["FGA"]+=1
                    elif shot_type == "3PT":
                        player_box_score["FGA"]+=1
                        player_box_score["3PA"]+=1

            elif basketball_event == "Free Throw":
                result = row['result']
                if result == "made":
                    player_box_score["FTA"]+=1
                    player_box_score["FTM"]+=1
                    player_box_score["PTS"]+=1
                elif result == "missed":
                    player_box_score["FTA"]+=1
    pass

print(f"box_score=>\n{box_score}\n")


  