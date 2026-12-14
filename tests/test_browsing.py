import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from browsing import FACETS, SEARCH_FIELDS, facet_tokens, matches, prepare_row


ROWS = [
    {
        "store": "Steam",
        "id": "10",
        "title": "Half-Life 2",
        "type": "game",
        "genres": "Action, FPS",
        "platforms": "Windows, Linux",
        "languages": "English<br/>French",
        "installation_status": "Installed",
        "personal_tags": "favorite*, Valve",
        "developers": "Valve",
        "publishers": "Valve",
        "description": "<p>The <b>oracle</b> decides.</p>",
        "favorite": True,
        "playtime": 120,
        "score": 96,
        "active": True,
    },
    {
        "store": "GOG",
        "id": "20",
        "title": "Spec Ops: The Line",
        "genres": "Action",
        "playtime": 0,
        "score": None,
        "active": False,
    },
    {
        "store": "Epic",
        "id": "30",
        "title": "Metro 2033",
    },
]

FILTERS = [
    {},
    {"search": ""},
    {"search": "half"},
    {"search": "HALF-LIFE"},
    {"search": "zzz nothing"},
    {"search": "oracle"},
    {"search": "valve"},
    {"favorites": True},
    {"store": "Steam"},
    {"store": "steam"},
    {"store": ["GOG", "Epic"]},
    {"type": "Game"},
    {"genres": ["rpg", "action"]},
    {"genres": ["Action"]},
    {"platforms": ["windows"]},
    {"platforms": ["Linux"]},
    {"languages": ["english"]},
    {"languages": ["french"]},
    {"installation_status": "Installed"},
    {"installation_status": "(Unknown)"},
    {"personal_tags": "Valve"},
    {"played": "Played"},
    {"played": "Unplayed (known)"},
    {"played": "Unknown playtime"},
    {"score": 90},
    {"score": 99},
    {"current": True},
    {"visible_stores": ["Steam", "GOG"]},
    {"visible_stores": ["Epic"]},
    {"search": "HALF", "store": "Steam", "played": "All"},
]


class BrowsingPrepTests(unittest.TestCase):
    def test_precomputed_prep_matches_inline_evaluation(self):
        for row in ROWS:
            prep = prepare_row(row)
            for filters in FILTERS:
                with self.subTest(store=row["store"], filters=filters):
                    self.assertEqual(
                        matches(row, filters), matches(row, filters, prep=prep)
                    )

    def test_prepare_row_facets_are_casefolded_tokens(self):
        for row in ROWS:
            _, facets = prepare_row(row)
            self.assertEqual(set(facets), set(FACETS))
            for key in FACETS:
                with self.subTest(store=row["store"], facet=key):
                    self.assertEqual(
                        facets[key],
                        frozenset(token.casefold() for token in facet_tokens(row, key)),
                    )

    def test_searchable_text_includes_all_search_fields(self):
        row = ROWS[0]
        searchable, _ = prepare_row(row)
        for key in SEARCH_FIELDS:
            with self.subTest(field=key):
                value = str(row.get(key) or "")
                if value:
                    self.assertIn(value.casefold(), searchable)
        # Descriptions stay raw (HTML tags included) in the search text; only
        # facet tokens get their markup stripped.
        self.assertIn("<p>the <b>oracle</b> decides.</p>", searchable)


if __name__ == "__main__":
    unittest.main()