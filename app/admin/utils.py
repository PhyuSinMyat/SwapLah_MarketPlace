"""Pure helpers and constants for the Admin epic (US-05, US-08, US-35).

These are framework-free so they can be unit-tested in isolation.
record_admin_action() takes an open DB connection as its first argument
rather than reaching for Flask's `g`, so it stays testable the same way.
"""

REPORT_STATUS_PENDING = 'PENDING'
REPORT_STATUS_RESOLVED = 'RESOLVED'

# US-05: a removed listing is set to this status; the public listings query
# (app/listings/routes.py) only returns status = 'active', so it disappears.
LISTING_STATUS_REMOVED = 'removed'

ACCOUNT_STATUS_ACTIVE = 'active'
ACCOUNT_STATUS_SUSPENDED = 'suspended'

ADMIN_PROTECTED_MESSAGE = 'Admin accounts cannot be suspended.'


def serialize_report(row):
    """Convert a joined reports row into the admin API response shape."""
    return {
        'id': row['id'],
        'listing_id': row['listing_id'],
        'listing_title': row['listing_title'],
        'reporter_id': row['reporter_id'],
        'reporter_name': row['reporter_name'],
        'reason': row['reason'],
        'description': row['description'],
        'status': row['status'],
        'submitted_at': row['submitted_at'],
    }


def serialize_user(row):
    """Convert a users row into the admin API response shape (no secrets)."""
    return {
        'id': row['id'],
        'student_id': row['student_id'],
        'display_name': row['display_name'],
        'email': row['email'],
        'is_admin': bool(row['is_admin']),
        'account_status': row['account_status'],
    }


# ---------------------------------------------------------------------------
# US-35 — Admin Audit Log: action vocabulary + write helper
# ---------------------------------------------------------------------------

ACTION_REMOVE_LISTING = 'REMOVE_LISTING'
ACTION_DISMISS_REPORT = 'DISMISS_REPORT'
ACTION_SUSPEND_USER = 'SUSPEND_USER'
ACTION_REINSTATE_USER = 'REINSTATE_USER'
ACTION_RESTORE_LISTING = 'RESTORE_LISTING'

# Human-readable text for each action_type (US-35 AC1). Kept as a mapping
# rather than derived from the constant so the wording can change without
# rewriting stored rows.
ACTION_LABELS = {
    ACTION_REMOVE_LISTING: 'Removed listing',
    ACTION_DISMISS_REPORT: 'Dismissed report',
    ACTION_SUSPEND_USER: 'Suspended user',
    ACTION_REINSTATE_USER: 'Reinstated user',
    ACTION_RESTORE_LISTING: 'Restored listing',
}

TARGET_TYPE_LISTING = 'listing'
TARGET_TYPE_USER = 'user'
TARGET_TYPE_REPORT = 'report'

# US-35 AC5: exact empty-state text (asserted verbatim by the tests).
NO_ADMIN_ACTIONS = 'No admin actions recorded.'


def record_admin_action(  # pylint: disable=too-many-positional-arguments
        db, admin_id, action_type, target_type, target_id, target_label):
    """Append one row to the admin audit trail and return its new row id.

    The six parameters mirror the admin_actions columns one-for-one; grouping
    them into an object would add indirection without removing any of them.

    *admin_id* must come from the server session (session['user_id']), never
    from request data — attribution is not spoofable (US-35 AC2).

    Callers are responsible for placing this on the success path only: after
    the action's own commit and below every rejection branch, so a refused
    action is never logged (US-35 AC4).
    """
    cursor = db.execute(
        'INSERT INTO admin_actions '
        '(admin_id, action_type, target_type, target_id, target_label) '
        'VALUES (?, ?, ?, ?, ?)',
        (admin_id, action_type, target_type, target_id, target_label),
    )
    db.commit()
    return cursor.lastrowid


def serialize_admin_action(row):
    """Convert a joined admin_actions row into the audit log response shape."""
    return {
        'id': row['id'],
        'admin_id': row['admin_id'],
        'admin_name': row['admin_name'],
        'action_type': row['action_type'],
        'action_label': ACTION_LABELS.get(row['action_type'], row['action_type']),
        'target_type': row['target_type'],
        'target_id': row['target_id'],
        'target_label': row['target_label'],
        'performed_at': row['performed_at'],
    }


# ---------------------------------------------------------------------------
# US-38 — Admin Search and Filter Users: WHERE-clause builders
# ---------------------------------------------------------------------------

# AC6: exact no-match text (asserted verbatim by the tests).
NO_USERS_MATCH = 'No users match your search.'

# AC3/AC4: only these values are honoured. Anything else is ignored rather
# than passed through to SQL, so ?status=deleted cannot silently return a
# wrong (or empty) result set.
VALID_STATUS_FILTERS = (ACCOUNT_STATUS_ACTIVE, ACCOUNT_STATUS_SUSPENDED)

ROLE_ADMIN = 'admin'
ROLE_STUDENT = 'student'
VALID_ROLE_FILTERS = (ROLE_ADMIN, ROLE_STUDENT)

# Every builder returns (sql_fragment, params). An empty fragment means the
# filter was not supplied (or was not recognised) and contributes no WHERE
# term at all — that is what keeps the no-parameter response identical to
# the pre-US-38 behaviour.
_NO_CLAUSE = ('', [])


def escape_like_wildcards(term):
    """Neutralise LIKE metacharacters so *term* matches literally.

    `%` and `_` are wildcards inside a LIKE pattern, so a search for '%' would
    otherwise match every row and 'a_ice' would match 'Alice'. AC1 specifies a
    substring match on the term as typed, so both are escaped (along with the
    escape character itself) and the clause declares ESCAPE '\\'.

    This is a correctness fix, not a safety one — the term is bound as a `?`
    parameter either way and can never alter the SQL.
    """
    return (term.replace('\\', '\\\\')
                .replace('%', '\\%')
                .replace('_', '\\_'))


def build_user_search_clause(search_term):
    """Substring, case-insensitive match on display name, email or student id.

    LOWER() is applied to both the column and the bound term: SQLite's LIKE is
    only case-insensitive for ASCII, so a term containing non-ASCII characters
    would otherwise miss (AC2).

    The term is always bound as a `?` parameter — never concatenated — so a
    value like  ' OR '1'='1  is treated as literal text to search for.
    """
    term = (search_term or '').strip()
    if not term:
        return _NO_CLAUSE
    pattern = f'%{escape_like_wildcards(term.lower())}%'
    clause = ("(LOWER(display_name) LIKE ? ESCAPE '\\' "
              "OR LOWER(email) LIKE ? ESCAPE '\\' "
              "OR LOWER(student_id) LIKE ? ESCAPE '\\')")
    return clause, [pattern, pattern, pattern]


def build_status_filter_clause(status_filter):
    """Restrict to one account status; ignore anything not in the allow-list."""
    status = (status_filter or '').strip().lower()
    if status not in VALID_STATUS_FILTERS:
        return _NO_CLAUSE
    return 'account_status = ?', [status]


def build_role_filter_clause(role_filter):
    """Restrict to admins or students; ignore anything not in the allow-list."""
    role = (role_filter or '').strip().lower()
    if role not in VALID_ROLE_FILTERS:
        return _NO_CLAUSE
    return 'is_admin = ?', [1 if role == ROLE_ADMIN else 0]


def build_user_query(search_term='', status_filter='', role_filter=''):
    """Compose the three builders into one parameterised SELECT (AC5).

    Supplied filters are joined with AND. With nothing supplied the WHERE
    clause is omitted entirely and the query is byte-for-byte the original
    US-08 listing query, which is what guarantees the unfiltered response is
    unchanged.

    Returns (sql, params). Only `?` placeholders are ever used; no caller
    input reaches the SQL text.
    """
    clauses, params = [], []
    for fragment, values in (
        build_user_search_clause(search_term),
        build_status_filter_clause(status_filter),
        build_role_filter_clause(role_filter),
    ):
        if fragment:
            clauses.append(fragment)
            params.extend(values)

    sql = ('SELECT id, student_id, display_name, email, is_admin, account_status '
           'FROM users')
    if clauses:
        sql += ' WHERE ' + ' AND '.join(clauses)
    sql += ' ORDER BY id'
    return sql, params


def any_filter_applied(search_term='', status_filter='', role_filter=''):
    """True when at least one *recognised* filter was supplied (AC6).

    Drives the no-match message, which must never appear on the plain
    unfiltered page. An unrecognised value (?status=deleted) is ignored here
    too, so it behaves exactly like the unfiltered request.
    """
    return any(fragment for fragment, _ in (
        build_user_search_clause(search_term),
        build_status_filter_clause(status_filter),
        build_role_filter_clause(role_filter),
    ))
