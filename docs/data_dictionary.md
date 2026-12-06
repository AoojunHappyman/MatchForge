# Silver data dictionary

All types below are Spark SQL types. Key nonnull constraints are enforced by the quality gate; Parquet readers may expose nullable physical schema metadata. Other fields are nullable unless explicitly identified as required context in data_quality.md. No player current-club column exists.

Every table additionally carries `source_file: string` (Bronze file URI) and `original_record: string` (full source object JSON, including unknown fields). JSON whitespace can be normalized; original bytes remain in Bronze. For exploded lineups/positions this is the original team roster object. For dimensions it is the deterministically selected source representative.

## competitions

Primary key: `competition_id`, `season_id`.

Foreign keys: none.

| Column | Type | Nullable | Source / derivation | Meaning |
|---|---|---|---|---|
| competition_id | int | No | `competition_id` | Competition id |
| season_id | int | No | `season_id` | Season id |
| competition_name | string | Yes | `competition_name` | Competition name |
| season_name | string | Yes | `season_name` | Season name |
| country_name | string | Yes | `country_name` | Country name |
| competition_gender | string | Yes | `competition_gender` | Competition gender |
| competition_international | boolean | Yes | `competition_international` | Competition international |
| competition_youth | boolean | Yes | `competition_youth` | Competition youth |

## matches

Primary key: `match_id`.

Foreign keys: (competition_id,season_id) -> competitions; home_team_id/away_team_id -> teams.

| Column | Type | Nullable | Source / derivation | Meaning |
|---|---|---|---|---|
| match_id | bigint | No | `match_id` | Match id |
| competition_id | int | Yes | `competition.competition_id` | Competition id |
| season_id | int | Yes | `season.season_id` | Season id |
| match_date | date | Yes | `match_date -> to_date(yyyy-MM-dd)` | Match date |
| kick_off | string | Yes | `kick_off` | Kick off |
| home_team_id | int | Yes | `home_team.home_team_id` | Home team id |
| away_team_id | int | Yes | `away_team.away_team_id` | Away team id |
| home_score | int | Yes | `home_score` | Home score |
| away_score | int | Yes | `away_score` | Away score |
| match_week | int | Yes | `match_week` | Match week |
| competition_stage | string | Yes | `competition_stage.name` | Competition stage |
| stadium_name | string | Yes | `stadium.name` | Stadium name |
| referee_name | string | Yes | `referee.name` | Referee name |

## teams

Primary key: `team_id`.

Foreign keys: none.

| Column | Type | Nullable | Source / derivation | Meaning |
|---|---|---|---|---|
| team_id | int | No | `home_team.home_team_id / away_team.away_team_id` | Team id |
| team_name | string | Yes | `home_team.home_team_name / away_team.away_team_name` | Team name |
| country_name | string | Yes | `home_team.country.name / away_team.country.name` | Country name |
| team_gender | string | Yes | `home_team.home_team_gender / away_team.away_team_gender` | Team gender |

## players

Primary key: `player_id`.

Foreign keys: none.

| Column | Type | Nullable | Source / derivation | Meaning |
|---|---|---|---|---|
| player_id | bigint | No | `lineup[].player_id` | Player id |
| player_name | string | Yes | `lineup[].player_name` | Player name |
| player_nickname | string | Yes | `lineup[].player_nickname` | Player nickname |
| country_name | string | Yes | `lineup[].country.name` | Country name |

## lineups

Primary key: `match_id`, `team_id`, `player_id`.

Foreign keys: match_id -> matches; team_id -> teams; player_id -> players.

| Column | Type | Nullable | Source / derivation | Meaning |
|---|---|---|---|---|
| match_id | bigint | No | `source filename` | Match id |
| team_id | int | No | `team_id` | Team id |
| player_id | bigint | No | `lineup[].player_id` | Player id |
| jersey_number | int | Yes | `lineup[].jersey_number` | Jersey number |

## player_positions

Primary key: `match_id`, `team_id`, `player_id`, `position_id`, `from_period`, `from_time`.

Foreign keys: (match_id,team_id,player_id) -> lineups.

| Column | Type | Nullable | Source / derivation | Meaning |
|---|---|---|---|---|
| match_id | bigint | No | `source filename` | Match id |
| team_id | int | No | `team_id` | Team id |
| player_id | bigint | No | `lineup[].player_id` | Player id |
| position_id | int | No | `lineup[].positions[].position_id` | Position id |
| position_name | string | Yes | `lineup[].positions[].position` | Position name |
| from_time | string | No | `lineup[].positions[].from` | From time |
| to_time | string | Yes | `lineup[].positions[].to` | To time; null final interval remains open |
| from_period | int | No | `lineup[].positions[].from_period` | From period |
| to_period | int | Yes | `lineup[].positions[].to_period` | To period; null final interval remains open |
| start_reason | string | Yes | `lineup[].positions[].start_reason` | Start reason |
| end_reason | string | Yes | `lineup[].positions[].end_reason` | End reason |

## events

Primary key: `event_id`.

Foreign keys: match_id -> matches; (competition_id,season_id) -> competitions; team_id/possession_team_id -> teams; player_id -> players; (match_id,team_id,player_id) -> lineups.

| Column | Type | Nullable | Source / derivation | Meaning |
|---|---|---|---|---|
| event_id | string | No | `id` | Event id |
| match_id | bigint | Yes | `source filename` | Match id |
| event_index | int | Yes | `index` | Source chronological ordering within match |
| period | int | Yes | `period` | Period |
| event_timestamp | string | Yes | `timestamp` | Period-relative clock; not UTC wall-clock time |
| minute | int | Yes | `minute` | Minute |
| second | int | Yes | `second` | Second |
| event_type_id | int | Yes | `type.id` | Event type id |
| event_type | string | Yes | `type.name` | Event type |
| possession | int | Yes | `possession` | Possession |
| possession_team_id | int | Yes | `possession_team.id` | Possession team id |
| play_pattern | string | Yes | `play_pattern.name` | Play pattern |
| team_id | int | Yes | `team.id` | Team id |
| player_id | bigint | Yes | `player.id` | Player id |
| position_id | int | Yes | `position.id` | Position id |
| position_name | string | Yes | `position.name` | Position name |
| location_x | double | Yes | `location[0]` | Location x |
| location_y | double | Yes | `location[1]` | Location y |
| duration | double | Yes | `duration` | Duration |
| under_pressure | boolean | Yes | `under_pressure` | Under pressure |
| competition_id | int | Yes | `matches.competition_id (join on match_id)` | Competition id |
| season_id | int | Yes | `matches.season_id (join on match_id)` | Season id |

## passes

Primary key: `event_id`.

Foreign keys: (event_id,match_id,team_id,player_id) -> events; recipient_id -> players; assisted_shot_id -> shots.

| Column | Type | Nullable | Source / derivation | Meaning |
|---|---|---|---|---|
| event_id | string | No | `id` | Event id |
| match_id | bigint | Yes | `source filename` | Match id |
| player_id | bigint | Yes | `player.id` | Player id |
| recipient_id | bigint | Yes | `pass.recipient.id` | Recipient id |
| team_id | int | Yes | `team.id` | Team id |
| start_x | double | Yes | `location[0]` | Start x |
| start_y | double | Yes | `location[1]` | Start y |
| end_x | double | Yes | `pass.end_location[0]` | End x |
| end_y | double | Yes | `pass.end_location[1]` | End y |
| pass_length | double | Yes | `pass.length` | Pass length |
| pass_angle | double | Yes | `pass.angle` | Pass angle in radians |
| pass_height | string | Yes | `pass.height.name` | Pass height |
| pass_type | string | Yes | `pass.type.name` | Pass type |
| pass_outcome | string | Yes | `pass.outcome.name` | Pass outcome |
| is_completed | boolean | Yes | `pass.outcome IS NULL` | Is completed |
| is_cross | boolean | Yes | `coalesce(pass.cross, false)` | Is cross |
| is_shot_assist | boolean | Yes | `coalesce(pass.shot_assist, false)` | Is shot assist |
| is_goal_assist | boolean | Yes | `coalesce(pass.goal_assist, false)` | Is goal assist |
| assisted_shot_id | string | Yes | `pass.assisted_shot_id` | Assisted shot id |

## shots

Primary key: `event_id`.

Foreign keys: (event_id,match_id,team_id,player_id) -> events; key_pass_id -> passes.

| Column | Type | Nullable | Source / derivation | Meaning |
|---|---|---|---|---|
| event_id | string | No | `id` | Event id |
| match_id | bigint | Yes | `source filename` | Match id |
| player_id | bigint | Yes | `player.id` | Player id |
| team_id | int | Yes | `team.id` | Team id |
| location_x | double | Yes | `location[0]` | Location x |
| location_y | double | Yes | `location[1]` | Location y |
| end_x | double | Yes | `shot.end_location[0]` | End x |
| end_y | double | Yes | `shot.end_location[1]` | End y |
| end_z | double | Yes | `shot.end_location[2] (optional)` | End z |
| xg | double | Yes | `shot.statsbomb_xg` | Source expected-goal probability; never estimated |
| shot_type | string | Yes | `shot.type.name` | Shot type |
| shot_outcome | string | Yes | `shot.outcome.name` | Shot outcome |
| body_part | string | Yes | `shot.body_part.name` | Body part |
| technique | string | Yes | `shot.technique.name` | Technique |
| is_goal | boolean | Yes | `shot.outcome.name = 'Goal'` | Is goal |
| key_pass_id | string | Yes | `shot.key_pass_id` | Key pass id |
