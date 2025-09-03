from time import sleep
from typing import Union

import requests
import urllib3

from loguru import logger

from bot import send_message

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

logger.add("logs/debug.json", format="{time} {level} {message}",
           level="DEBUG", rotation="100 KB", compression="zip",
           serialize=True)


def get_message(win_map):
    game_name, game_id, match_name, league, time, odds, match_format, curr_coef, team_name = win_map.values()
    message = f"{game_name} {league} ({time})\n" \
              f"{match_name} bo{match_format}\n" \
              f"\n" \
              f"{team_name} winner -> {curr_coef}"
    send_message(message)
    try:
        logger.info(message)
        logger.info("message sent")
    except UnicodeEncodeError as ex:
        logger.critical(f"unicode error, unknown char: {ex}")


def get_alter_message(win_map, coef: Union[float, str]):
    game_name, game_id, match_name, league, time, odds, match_format, curr_coef, team_name = win_map.values()
    message = f"{game_name} {league} ({time})\n" \
              f"{match_name} bo{match_format}\n" \
              f"\n" \
              f"old odds: {team_name} winner -> {coef}\n" \
              f"new odds: {team_name} winner -> {curr_coef}"
    try:
        send_message(message)
        logger.info(message)
        logger.info("message sent")
    except UnicodeEncodeError:
        logger.error("unicode error, unknown char. probably u2060 in text")
        message = message.replace("\u2060", "")
        send_message(message)


def find_game(win_map):
    game_id = win_map["id игры"]
    first_coef = win_map["коеффициент"]
    team_name = win_map["название команды"]
    fctn = first_coef + team_name
    lines: dict[int, str] = {}
    list_id: list[int] = []
    with open("db.txt", "r", encoding="utf-8") as file:
        logger.debug("reading db")
        for item in file.readlines():
            item = item.replace("\n", "")
            line, coef, tn = item.strip().split("-")
            list_id.append(int(line))
            lines[int(line)] = f"{coef}{tn}"
            coeftn = f"{coef}{tn}"
        if list_id.count(game_id) < 1:
            get_message(win_map)
        if game_id == int(line)  and str(fctn) != coeftn and team_name == tn:
            get_alter_message(win_map, first_coef)

    with open("db.txt", "a", encoding="utf-8") as f:
        f.write(f"\n{game_id}-{str(first_coef)}-{str(team_name)}")
        logger.debug("writing bet to db")


def get_match(result):
    for game in result['result'][:5]:
        game_name = game["game_name"]
        game_id = game["id"]
        match_name = game["match_short_name"]
        league_name = game["tournament_short_name"]
        start_time = game["start_time"]
        match_format = game["round"][2:]
        try:
            for odds in game["odds"]:
                if odds["group_short_name"] == "Winner":
                    final_odds = odds['odds'] + " " + odds["name"] + " " + odds["group_short_name"]
                    team_name = odds["name"]
                    coef = odds["odds"]
                    win_map = {
                        "название игры": game_name,
                        "id игры": game_id,
                        "название матча": match_name,
                        "название турнира": league_name,
                        "время начала матча": start_time,
                        "ставки на матч": final_odds,
                        "формат матча": match_format,
                        "коеффициент": coef,
                        "название команды": team_name,
                    }
                    find_game(win_map)
        except KeyError:
            print(f"odds is not avaliable for {match_name}")
            continue


def get_matches():
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:129.0) Gecko/20100101 Firefox/129.0',
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'ru-RU,ru;q=0.8,en-US;q=0.5,en;q=0.3',
        'lang': 'zh-CN',
        'Origin': 'https://raybet3.com',
        'DNT': '1',
        'Sec-GPC': '1',
        'Sec-Fetch-Dest': 'empty',
        'Sec-Fetch-Mode': 'cors',
        'Sec-Fetch-Site': 'cross-site',
        'Connection': 'keep-alive',
    }

    params = {
        'page': '1',
        'match_type': '2',
    }

    response = requests.get('https://cfinfo.365raylinks.com/v2/match', params=params, headers=headers, verify=False)
    result = response.json()
    get_match(result)


def main():
    get_matches()


if __name__ == "__main__":
    while True:
        main()
        logger.info("sleeping...")
        sleep(3600)
