"""the contest's Glicko-2 state

The methodology page recomputes a contest's rating change step by step from both
athletes' state before it: api.contest gives it exact (skill, RD and volatility; the
other columns are rounded for the page).

Revision ID: c5e1a7d3f902
Revises: e2c4a6b8d015
Create Date: 2026-12-02 18:00:00

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c5e1a7d3f902"
down_revision: Union[str, Sequence[str], None] = "e2c4a6b8d015"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SIGNATURE = "api.contest(integer)"

CONTEST = """CREATE FUNCTION api.contest(contest_id integer)
 RETURNS TABLE(contest_id integer, competition_id integer, competition text, competition_rank text, city text, day date, weight text, round text, duration text, golden_score boolean, winner_id integer, white_id integer, white_family_name text, white_given_name text, white_country text, white_place_before bigint, white_ippon integer, white_waza integer, white_yuko integer, white_shido integer, white_win_probability double precision, white_rating_before integer, white_rating_after integer, white_rd_before integer, white_rd_after integer, white_score_before integer, white_score_after integer, blue_id integer, blue_family_name text, blue_given_name text, blue_country text, blue_place_before bigint, blue_ippon integer, blue_waza integer, blue_yuko integer, blue_shido integer, blue_win_probability double precision, blue_rating_before integer, blue_rating_after integer, blue_rd_before integer, blue_rd_after integer, blue_score_before integer, blue_score_after integer, walkover text, white_glicko jsonb, blue_glicko jsonb)
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
    -- Place: in the weight's table the day before the contest. No rating rows for
    -- a contest that was not fought or not rated (a bye, a walkover, not decided yet,
    -- another kind of event or category). walkover: ajr.contest_walkover's reason
    -- (fusen: tagged Fusen-Gachi; likely: nothing was fought), null for a fight.
    select ct.id,
           cm.id,
           cm.name::text,
           cm.rank_name::text,
           cm.city::text,
           coalesce(white_rc.fought_on, ct.started_at::date, cm.date_from),
           ct.weight::text,
           ct.stage,  -- the stage, from the final (ajr.fill_stages)
           ct.duration::text,
           ct.golden_score,
           ct.winner_id,
           ct.white_id,
           white_a.family_name::text,
           white_a.given_name::text,
           white_co.ioc::text,
           (select b.place
            from ajr.board_at(white_rc.weight, white_rc.fought_on - 1) b
            where b.athlete_id = ct.white_id),
           ct.ippon_w,
           ct.waza_w,
           ct.yuko_w,
           ct.penalty_w,
           white_rc.win_probability,
           round(white_rc.rating_before)::integer,
           round(white_rc.rating_after)::integer,
           round(white_rc.rd_before)::integer,
           round(white_rc.rd_after)::integer,
           round(white_rc.rating_before - s.rd_factor * white_rc.rd_before)::integer,
           round(white_rc.rating_after - s.rd_factor * white_rc.rd_after)::integer,
           ct.blue_id,
           blue_a.family_name::text,
           blue_a.given_name::text,
           blue_co.ioc::text,
           (select b.place
            from ajr.board_at(blue_rc.weight, blue_rc.fought_on - 1) b
            where b.athlete_id = ct.blue_id),
           ct.ippon_b,
           ct.waza_b,
           ct.yuko_b,
           ct.penalty_b,
           blue_rc.win_probability,
           round(blue_rc.rating_before)::integer,
           round(blue_rc.rating_after)::integer,
           round(blue_rc.rd_before)::integer,
           round(blue_rc.rd_after)::integer,
           round(blue_rc.rating_before - s.rd_factor * blue_rc.rd_before)::integer,
           round(blue_rc.rating_after - s.rd_factor * blue_rc.rd_after)::integer,
           (select w.reason::text from ajr.contest_walkover w where w.contest_id = ct.id),
           -- the exact Glicko-2 state before the contest (the methodology recomputes it)
           jsonb_build_object('skill', white_rc.rating_before, 'rd', white_rc.rd_before,
                              'volatility', white_rc.volatility_before),
           jsonb_build_object('skill', blue_rc.rating_before, 'rd', blue_rc.rd_before,
                              'volatility', blue_rc.volatility_before)
    from ajr.contest ct
    join ajr.competition cm on cm.id = ct.competition_id
    cross join ajr.rating_settings s
    left join ajr.athlete white_a on white_a.id = ct.white_id
    left join ajr.country white_co on white_co.id = white_a.country_id
    left join ajr.rating_change white_rc
        on white_rc.contest_id = ct.id and white_rc.athlete_id = ct.white_id
    left join ajr.athlete blue_a on blue_a.id = ct.blue_id
    left join ajr.country blue_co on blue_co.id = blue_a.country_id
    left join ajr.rating_change blue_rc
        on blue_rc.contest_id = ct.id and blue_rc.athlete_id = ct.blue_id
    where ct.id = contest.contest_id
$function$
"""

OLD_CONTEST = """CREATE FUNCTION api.contest(contest_id integer)
 RETURNS TABLE(contest_id integer, competition_id integer, competition text, competition_rank text, city text, day date, weight text, round text, duration text, golden_score boolean, winner_id integer, white_id integer, white_family_name text, white_given_name text, white_country text, white_place_before bigint, white_ippon integer, white_waza integer, white_yuko integer, white_shido integer, white_win_probability double precision, white_rating_before integer, white_rating_after integer, white_rd_before integer, white_rd_after integer, white_score_before integer, white_score_after integer, blue_id integer, blue_family_name text, blue_given_name text, blue_country text, blue_place_before bigint, blue_ippon integer, blue_waza integer, blue_yuko integer, blue_shido integer, blue_win_probability double precision, blue_rating_before integer, blue_rating_after integer, blue_rd_before integer, blue_rd_after integer, blue_score_before integer, blue_score_after integer, walkover text)
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
    -- Place: in the weight's table the day before the contest. No rating rows for
    -- a contest that was not fought or not rated (a bye, a walkover, not decided yet,
    -- another kind of event or category). walkover: ajr.contest_walkover's reason
    -- (fusen: tagged Fusen-Gachi; likely: nothing was fought), null for a fight.
    select ct.id,
           cm.id,
           cm.name::text,
           cm.rank_name::text,
           cm.city::text,
           coalesce(white_rc.fought_on, ct.started_at::date, cm.date_from),
           ct.weight::text,
           ct.stage,  -- the stage, from the final (ajr.fill_stages)
           ct.duration::text,
           ct.golden_score,
           ct.winner_id,
           ct.white_id,
           white_a.family_name::text,
           white_a.given_name::text,
           white_co.ioc::text,
           (select b.place
            from ajr.board_at(white_rc.weight, white_rc.fought_on - 1) b
            where b.athlete_id = ct.white_id),
           ct.ippon_w,
           ct.waza_w,
           ct.yuko_w,
           ct.penalty_w,
           white_rc.win_probability,
           round(white_rc.rating_before)::integer,
           round(white_rc.rating_after)::integer,
           round(white_rc.rd_before)::integer,
           round(white_rc.rd_after)::integer,
           round(white_rc.rating_before - s.rd_factor * white_rc.rd_before)::integer,
           round(white_rc.rating_after - s.rd_factor * white_rc.rd_after)::integer,
           ct.blue_id,
           blue_a.family_name::text,
           blue_a.given_name::text,
           blue_co.ioc::text,
           (select b.place
            from ajr.board_at(blue_rc.weight, blue_rc.fought_on - 1) b
            where b.athlete_id = ct.blue_id),
           ct.ippon_b,
           ct.waza_b,
           ct.yuko_b,
           ct.penalty_b,
           blue_rc.win_probability,
           round(blue_rc.rating_before)::integer,
           round(blue_rc.rating_after)::integer,
           round(blue_rc.rd_before)::integer,
           round(blue_rc.rd_after)::integer,
           round(blue_rc.rating_before - s.rd_factor * blue_rc.rd_before)::integer,
           round(blue_rc.rating_after - s.rd_factor * blue_rc.rd_after)::integer,
           (select w.reason::text from ajr.contest_walkover w where w.contest_id = ct.id)
    from ajr.contest ct
    join ajr.competition cm on cm.id = ct.competition_id
    cross join ajr.rating_settings s
    left join ajr.athlete white_a on white_a.id = ct.white_id
    left join ajr.country white_co on white_co.id = white_a.country_id
    left join ajr.rating_change white_rc
        on white_rc.contest_id = ct.id and white_rc.athlete_id = ct.white_id
    left join ajr.athlete blue_a on blue_a.id = ct.blue_id
    left join ajr.country blue_co on blue_co.id = blue_a.country_id
    left join ajr.rating_change blue_rc
        on blue_rc.contest_id = ct.id and blue_rc.athlete_id = ct.blue_id
    where ct.id = contest.contest_id
$function$
"""


def replace(sql: str) -> None:
    op.execute(f"drop function {SIGNATURE}")  # its columns change
    op.execute(sql)
    op.execute(f"revoke execute on function {SIGNATURE} from public")
    op.execute(f"grant execute on function {SIGNATURE} to anon, authenticated")


def upgrade() -> None:
    """Upgrade schema."""
    replace(CONTEST)


def downgrade() -> None:
    """Downgrade schema."""
    replace(OLD_CONTEST)
