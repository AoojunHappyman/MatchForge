SELECT team_id, team_name, goals_for, xg, matches_played FROM team_tournament_stats ORDER BY xg DESC NULLS LAST, team_id;
