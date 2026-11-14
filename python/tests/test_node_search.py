import sqlite3

import pytest

from harbour_stinkyfish.node_search import (
    NodeSearchCriteria,
    NodeSearchDateOperator,
    NodeSearchMatchMode,
    NodeSearchScope,
)
from harbour_stinkyfish.node_store import NodeStore


@pytest.fixture
def search_store(tmp_path):
    database_path = tmp_path / 'search.sqlite'
    store = NodeStore(database_path)
    with sqlite3.connect(database_path) as connection:
        connection.executemany(
            'INSERT INTO NodeMetaData '
            '(id, parentId, position, type, title, description, priority, due_date, mode) '
            'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
            [
                (1, 0, 0, 'NOTE', 'Root ßeta', 'Needle', 0, '', 0),
                (2, 0, 1, 'TODO', 'Other root', '', 2, '2026-03-10', 0),
                (3, 1, 0, 'FUTURE_KIND', 'Child', '', None, None, 0),
                (4, 3, 0, 'CALC', 'Deep Needle', '', 3, 'not-a-date', 0),
                (5, 1, 1, 'NOTE', 'Sibling needle', '', 1, '2026-03-10T20:00:00', 0),
                (6, 2, 0, 'NOTE', 'Second branch', '', None, '2026-03-11', 0),
            ],
        )
        connection.executemany(
            'INSERT INTO NodeDataNote (refId) VALUES (?)', [(1,), (5,), (6,)]
        )
        connection.execute('INSERT INTO NodeDataTodo (refId, status) VALUES (2, 50)')
        connection.executemany(
            'INSERT INTO NodeDataCalc (refId, operator, value) VALUES (?, ?, ?)',
            [(4, '+', '2')],
        )
    return store


def test_search_scopes_and_excludes_subtree_anchor(search_store):
    direct = search_store.search_nodes(
        NodeSearchCriteria(anchor_id=1, scope=NodeSearchScope.CURRENT_LEVEL, query='needle')
    )
    subtree = search_store.search_nodes(
        NodeSearchCriteria(anchor_id=1, scope=NodeSearchScope.CURRENT_SUBTREE, query='needle')
    )
    all_nodes = search_store.search_nodes(
        NodeSearchCriteria(anchor_id=1, scope=NodeSearchScope.ALL_NODES, query='needle')
    )

    assert [item['node']['id'] for item in direct['results']] == [5]
    assert [item['node']['id'] for item in subtree['results']] == [4, 5]
    assert [item['node']['id'] for item in all_nodes['results']] == [1, 4, 5]


def test_home_subtree_and_all_scopes_return_same_nodes(search_store):
    subtree = search_store.search_nodes(
        NodeSearchCriteria(anchor_id=0, scope=NodeSearchScope.CURRENT_SUBTREE, query='e')
    )
    all_nodes = search_store.search_nodes(
        NodeSearchCriteria(anchor_id=0, scope=NodeSearchScope.ALL_NODES, query='e')
    )

    assert [item['node']['id'] for item in subtree['results']] == [
        item['node']['id'] for item in all_nodes['results']
    ]


def test_search_uses_literal_unicode_lowercase_and_trims_input(search_store):
    sharp_s = search_store.search_nodes(
        NodeSearchCriteria(anchor_id=0, scope=NodeSearchScope.ALL_NODES, query='  ßE  ')
    )
    uppercase_ss = search_store.search_nodes(
        NodeSearchCriteria(anchor_id=0, scope=NodeSearchScope.ALL_NODES, query='SS')
    )

    assert [item['node']['id'] for item in sharp_s['results']] == [1]
    assert [item['node']['id'] for item in uppercase_ss['results']] == []


def test_search_matches_title_or_description_and_ignores_short_query(search_store):
    description_match = search_store.search_nodes(
        NodeSearchCriteria(anchor_id=0, scope=NodeSearchScope.ALL_NODES, query=' needle ')
    )
    short_query = search_store.search_nodes(
        NodeSearchCriteria(anchor_id=0, scope=NodeSearchScope.ALL_NODES, query='x')
    )

    assert [item['node']['id'] for item in description_match['results']] == [1, 4, 5]
    assert short_query['results'] == []


def test_search_filters_combine_type_priority_and_dates(search_store):
    filtered = search_store.search_nodes(
        NodeSearchCriteria(
            anchor_id=0,
            scope=NodeSearchScope.ALL_NODES,
            node_types=('NOTE', 'CALC'),
            priorities=(1, 3),
            date_operator=NodeSearchDateOperator.BETWEEN,
            date_start='2026-03-10',
            date_end='2026-03-10',
            match_mode=NodeSearchMatchMode.AND,
        )
    )
    disjunction = search_store.search_nodes(
        NodeSearchCriteria(
            anchor_id=0,
            scope=NodeSearchScope.ALL_NODES,
            node_types=('NOTE',),
            priorities=(3,),
            match_mode=NodeSearchMatchMode.OR,
        )
    )

    assert [item['node']['id'] for item in filtered['results']] == [5]
    assert [item['node']['id'] for item in disjunction['results']] == [1, 4, 5, 6]


@pytest.mark.parametrize(
    ('date_operator', 'date_start', 'date_end', 'expected_ids'),
    [
        ('before', '2026-03-11', None, [5, 2]),
        ('after', '2026-03-10', None, [6]),
        ('between', '2026-03-10', '2026-03-11', [5, 2, 6]),
    ],
)
def test_search_compares_dates_strictly_or_inclusively(
    search_store,
    date_operator,
    date_start,
    date_end,
    expected_ids,
):
    results = search_store.search_nodes(
        NodeSearchCriteria(
            anchor_id=0,
            scope=NodeSearchScope.ALL_NODES,
            priorities=(None, 0, 1, 2, 3),
            date_operator=NodeSearchDateOperator(date_operator),
            date_start=date_start,
            date_end=date_end,
        )
    )

    assert [item['node']['id'] for item in results['results']] == expected_ids


def test_search_supports_unset_priority_and_no_date_alternative(search_store):
    results = search_store.search_nodes(
        NodeSearchCriteria(
            anchor_id=0,
            scope=NodeSearchScope.ALL_NODES,
            priorities=(None,),
            date_operator=NodeSearchDateOperator.BEFORE,
            date_start='2026-03-11',
            include_no_date=True,
        )
    )

    assert [item['node']['id'] for item in results['results']] == [3]


def test_search_no_date_matches_null_and_empty_but_not_malformed_values(search_store):
    with sqlite3.connect(search_store.database_path) as connection:
        connection.execute('UPDATE NodeMetaData SET due_date = ? WHERE id = 1', ('',))

    results = search_store.search_nodes(
        NodeSearchCriteria(
            anchor_id=0,
            scope=NodeSearchScope.ALL_NODES,
            include_no_date=True,
        )
    )

    assert [item['node']['id'] for item in results['results']] == [1, 3]


def test_search_reports_scope_types_independently_of_other_filters(search_store):
    results = search_store.search_nodes(
        NodeSearchCriteria(
            anchor_id=1,
            scope=NodeSearchScope.CURRENT_SUBTREE,
            query='absent',
            node_types=('NOTE',),
        )
    )

    assert results['available_types'] == ['CALC', 'FUTURE_KIND', 'NOTE']
    assert results['results'] == []

    absent_type = search_store.search_nodes(
        NodeSearchCriteria(
            anchor_id=1,
            scope=NodeSearchScope.CURRENT_SUBTREE,
            node_types=('TODO',),
        )
    )
    assert absent_type['available_types'] == ['CALC', 'FUTURE_KIND', 'NOTE']
    assert absent_type['results'] == []


def test_search_returns_complete_records_paths_and_stable_group_order(search_store):
    results = search_store.search_nodes(
        NodeSearchCriteria(anchor_id=0, scope=NodeSearchScope.ALL_NODES, query='needle')
    )

    assert [item['node']['id'] for item in results['results']] == [1, 4, 5]
    assert [node['id'] for node in results['results'][1]['parent_path']] == [1, 3]
    assert [node['id'] for node in results['results'][2]['parent_path']] == [1]
    assert results['results'][0]['node']['payload'] == {}
    assert results['total'] == 3


def test_search_paginates_without_changing_order_or_repeating_data(search_store):
    first_page = search_store.search_nodes(
        NodeSearchCriteria(
            anchor_id=0,
            scope=NodeSearchScope.ALL_NODES,
            query='needle',
            query_batch_size=2,
        )
    )
    second_page = search_store.search_nodes(
        NodeSearchCriteria(
            anchor_id=0,
            scope=NodeSearchScope.ALL_NODES,
            query='needle',
            offset=2,
            query_batch_size=2,
        )
    )

    assert [item['node']['id'] for item in first_page['results']] == [1, 4]
    assert [item['node']['id'] for item in second_page['results']] == [5]
    assert first_page['has_more'] is True
    assert second_page['has_more'] is False


def test_search_validates_scope_date_ranges_and_requires_active_criteria(search_store):
    inactive = search_store.search_nodes(
        NodeSearchCriteria(anchor_id=0, scope=NodeSearchScope.ALL_NODES)
    )

    assert inactive['results'] == []
    with pytest.raises(ValueError, match='scope'):
        NodeSearchCriteria(anchor_id=0, scope='invalid')
    with pytest.raises(ValueError, match='Match mode'):
        NodeSearchCriteria(anchor_id=0, match_mode='INVALID')
    with pytest.raises(ValueError, match='Due-date operator'):
        NodeSearchCriteria(anchor_id=0, date_operator='invalid')
    with pytest.raises(ValueError, match='date range'):
        search_store.search_nodes(
            NodeSearchCriteria(
                anchor_id=0,
                scope=NodeSearchScope.ALL_NODES,
                date_operator=NodeSearchDateOperator.BETWEEN,
                date_start='2026-03-12',
                date_end='2026-03-10',
            )
        )
