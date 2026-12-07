SELECT player_id, player_name, goals, xg, goals - xg AS goals_minus_xg FROM player_tournament_stats ORDER BY goals_minus_xg DESC NULLS LAST, player_id;
