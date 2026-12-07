SELECT player_id, player_name, minutes_played, xg, xg_per90 FROM player_tournament_stats WHERE minutes_played >= :min_minutes ORDER BY xg_per90 DESC NULLS LAST, player_id LIMIT 10;
