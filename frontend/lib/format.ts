export function format(value: unknown, decimals = 0): string {
  return typeof value === "number" && Number.isFinite(value)
    ? value.toLocaleString("en-GB", {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals,
      })
    : "N/A";
}
export function metric(key: string, value: unknown) {
  return (
    format(
      value,
      /xg|xga|xa|per90|per_match/.test(key)
        ? 2
        : /minutes|pct/.test(key)
          ? 1
          : 0,
    ) + (key.endsWith("_pct") && typeof value === "number" ? "%" : "")
  );
}
export const labels: Record<string, string> = {
  player_name: "Player",
  team_name: "Team",
  primary_position: "Position",
  position_name: "Position",
  minutes_played: "Minutes",
  goals: "Goals",
  goals_for: "Goals for",
  goals_against: "Goals against",
  assists: "Assists",
  xg: "xG",
  xa: "xA",
  xga: "xGA",
  xg_per90: "xG / 90",
  xa_per90: "xA / 90",
  goals_per90: "Goals / 90",
  shots_per90: "Shots / 90",
  pass_completion_pct: "Pass %",
  chances_created: "Chances",
  appearances: "Appearances",
  matches_played: "Matches",
  wins: "Wins",
  draws: "Draws",
  losses: "Losses",
  xg_difference: "xG difference",
  clean_sheets: "Clean sheets",
  shots: "Shots",
  shots_on_target: "On target",
  match_date: "Date",
  competition_stage: "Stage",
  opponent_team_name: "Opponent",
  passes_attempted: "Attempted passes",
  passes_completed: "Completed passes",
};
