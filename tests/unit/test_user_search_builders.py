"""Unit tests — user search/filter clause builders (app/admin/utils.py, US-38).

Pure string/params builders: no app context, no DB. These pin the two
properties the API tests can only observe indirectly — that caller input is
never interpolated into the SQL text, and that an unsupplied or unrecognised
filter contributes no WHERE term at all.
"""
from app.admin.utils import (
    build_user_search_clause,
    build_status_filter_clause,
    build_role_filter_clause,
    build_user_query,
    any_filter_applied,
    escape_like_wildcards,
    NO_USERS_MATCH,
)

BASE_SQL = ('SELECT id, student_id, display_name, email, is_admin, account_status '
            'FROM users ORDER BY id')


# ---------------------------------------------------------------------------
# Search clause
# ---------------------------------------------------------------------------

def test_search_clause_covers_all_three_columns_with_lower_on_both_sides():
    clause, params = build_user_search_clause('Alice')
    assert 'LOWER(display_name) LIKE ?' in clause
    assert 'LOWER(email) LIKE ?' in clause
    assert 'LOWER(student_id) LIKE ?' in clause
    # Term is lowered too — LOWER() on both sides, not just the column.
    assert params == ['%alice%', '%alice%', '%alice%']


def test_search_clause_is_empty_for_blank_input():
    assert build_user_search_clause('') == ('', [])
    assert build_user_search_clause(None) == ('', [])
    assert build_user_search_clause('   ') == ('', [])


def test_search_clause_never_embeds_the_term_in_the_sql():
    """The injection payload appears in params only, never in the SQL text."""
    payload = "' OR '1'='1"
    clause, params = build_user_search_clause(payload)
    assert payload.lower() not in clause.lower()
    assert 'OR 1=1' not in clause.replace(' ', '')
    assert clause.count('?') == 3          # exactly three bound placeholders
    assert params == [f'%{payload.lower()}%'] * 3


def test_search_clause_placeholder_count_matches_param_count():
    clause, params = build_user_search_clause('x')
    assert clause.count('?') == len(params)


# ---------------------------------------------------------------------------
# LIKE wildcard escaping — '%' and '_' must match literally, not as wildcards
# ---------------------------------------------------------------------------

def test_escape_like_wildcards_neutralises_percent_and_underscore():
    assert escape_like_wildcards('100%') == '100\\%'
    assert escape_like_wildcards('a_ice') == 'a\\_ice'


def test_escape_like_wildcards_escapes_the_escape_character_first():
    """A literal backslash must not turn the next char into an escape."""
    assert escape_like_wildcards('a\\b') == 'a\\\\b'
    assert escape_like_wildcards('\\%') == '\\\\\\%'


def test_escape_like_wildcards_leaves_ordinary_text_alone():
    assert escape_like_wildcards('alice') == 'alice'
    assert escape_like_wildcards("' OR '1'='1") == "' OR '1'='1"


def test_search_clause_declares_an_escape_character():
    clause, _ = build_user_search_clause('x')
    assert clause.count("ESCAPE '\\'") == 3      # one per LIKE


def test_search_clause_escapes_wildcards_in_the_bound_pattern():
    """A bare % is bound as an escaped literal, not a match-everything pattern."""
    _, params = build_user_search_clause('%')
    assert params == ['%\\%%'] * 3               # outer %..% wrap an escaped %


def test_search_clause_escapes_underscore_in_the_bound_pattern():
    _, params = build_user_search_clause('a_ice')
    assert params == ['%a\\_ice%'] * 3


# ---------------------------------------------------------------------------
# Status filter
# ---------------------------------------------------------------------------

def test_status_clause_accepts_the_allowed_values():
    assert build_status_filter_clause('active') == ('account_status = ?', ['active'])
    assert build_status_filter_clause('suspended') == (
        'account_status = ?', ['suspended'],
    )


def test_status_clause_is_case_insensitive():
    assert build_status_filter_clause('ACTIVE') == ('account_status = ?', ['active'])


def test_status_clause_ignores_unknown_values():
    for bad in ('deleted', 'banned', 'ACTIVE; DROP TABLE users', '1=1', ''):
        assert build_status_filter_clause(bad) == ('', [])


# ---------------------------------------------------------------------------
# Role filter
# ---------------------------------------------------------------------------

def test_role_clause_maps_to_the_is_admin_column():
    assert build_role_filter_clause('admin') == ('is_admin = ?', [1])
    assert build_role_filter_clause('student') == ('is_admin = ?', [0])


def test_role_clause_is_case_insensitive():
    assert build_role_filter_clause('Admin') == ('is_admin = ?', [1])


def test_role_clause_ignores_unknown_values():
    for bad in ('superuser', 'moderator', "admin' OR '1'='1", ''):
        assert build_role_filter_clause(bad) == ('', [])


# ---------------------------------------------------------------------------
# Composition
# ---------------------------------------------------------------------------

def test_query_with_no_filters_has_no_where_clause():
    """This is what keeps the unfiltered endpoint byte-for-byte unchanged."""
    sql, params = build_user_query()
    assert sql == BASE_SQL
    assert 'WHERE' not in sql
    assert not params


def test_query_with_one_filter_has_a_single_where_term():
    sql, params = build_user_query(status_filter='active')
    assert sql == BASE_SQL.replace(' ORDER BY id',
                                   ' WHERE account_status = ? ORDER BY id')
    assert params == ['active']


def test_query_composes_all_three_with_and():
    sql, params = build_user_query('alice', 'active', 'student')
    assert sql.count(' AND ') == 2
    assert 'WHERE' in sql
    assert sql.endswith(' ORDER BY id')
    assert params == ['%alice%', '%alice%', '%alice%', 'active', 0]


def test_query_placeholder_count_always_matches_param_count():
    for args in (
        (), ('alice',), ('', 'active'), ('', '', 'admin'),
        ('alice', 'suspended', 'student'),
    ):
        sql, params = build_user_query(*args)
        assert sql.count('?') == len(params)


def test_query_ignores_unknown_filter_values_entirely():
    sql, params = build_user_query('', 'deleted', 'superuser')
    assert sql == BASE_SQL
    assert not params


def test_query_never_contains_caller_input():
    sql, _ = build_user_query("'; DROP TABLE users; --", 'deleted', 'superuser')
    assert 'DROP' not in sql.upper()
    assert 'deleted' not in sql
    assert 'superuser' not in sql


# ---------------------------------------------------------------------------
# any_filter_applied — drives the AC6 message
# ---------------------------------------------------------------------------

def test_any_filter_applied_false_when_nothing_supplied():
    assert any_filter_applied() is False
    assert any_filter_applied('', '', '') is False
    assert any_filter_applied('  ') is False


def test_any_filter_applied_true_for_each_recognised_filter():
    assert any_filter_applied('alice') is True
    assert any_filter_applied('', 'active') is True
    assert any_filter_applied('', '', 'admin') is True


def test_any_filter_applied_false_for_unrecognised_values():
    """?status=deleted is ignored, so it must not trigger the no-match text."""
    assert any_filter_applied('', 'deleted') is False
    assert any_filter_applied('', '', 'superuser') is False


def test_no_match_message_is_exact():
    assert NO_USERS_MATCH == 'No users match your search.'
