SELECT team_id, team_name, xg, xga, xg_difference FROM team_tournament_stats ORDER BY xg_difference DESC NULLS LAST, team_id;
