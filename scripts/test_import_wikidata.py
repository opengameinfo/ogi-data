import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from import_wikidata import (  # noqa: E402
    build_record,
    collect_referenced_entity_ids,
    label_for,
)


class ImportWikidataTests(unittest.TestCase):
    def entity(self):
        return {
            "id": "Q1",
            "labels": {"en": {"language": "en", "value": "Example Game"}},
            "descriptions": {
                "en": {"language": "en", "value": "a 2020 video game"}
            },
            "claims": {
                "P178": [self.entity_statement("Q10")],
                "P123": [self.entity_statement("Q11")],
                "P136": [self.entity_statement("Q12")],
                "P404": [self.entity_statement("Q13")],
                "P400": [self.entity_statement("Q14")],
                "P179": [self.entity_statement("Q15")],
                "P1733": [self.string_statement("123")],
                "P852": [self.entity_statement("Q16")],
                "P577": [
                    self.time_statement(
                        "2020-02-03",
                        precision=11,
                        qualifiers={
                            "P400": [self.snak_entity("Q14")],
                            "P291": [self.snak_entity("Q17")],
                        },
                    ),
                    self.time_statement("2021-00-00", precision=9),
                ],
                "P856": [self.string_statement("https://example.invalid")],
            },
        }

    @staticmethod
    def entity_statement(entity_id, rank="normal"):
        return {
            "rank": rank,
            "mainsnak": {
                "snaktype": "value",
                "datavalue": {
                    "value": {"id": entity_id},
                },
            },
        }

    @staticmethod
    def string_statement(value, rank="normal"):
        return {
            "rank": rank,
            "mainsnak": {
                "snaktype": "value",
                "datavalue": {"value": value},
            },
        }

    @classmethod
    def time_statement(cls, date, precision, qualifiers=None, rank="normal"):
        statement = cls.string_statement(
            {
                "time": f"+{date}T00:00:00Z",
                "precision": precision,
            },
            rank,
        )
        statement["qualifiers"] = qualifiers or {}
        return statement

    @staticmethod
    def snak_entity(entity_id):
        return {"datavalue": {"value": {"id": entity_id}}}

    @staticmethod
    def labels():
        values = {
            "Q10": "Example Studio",
            "Q11": "Example Publisher",
            "Q12": "Action game",
            "Q13": "single-player video game",
            "Q14": "Microsoft Windows",
            "Q15": "Example series",
            "Q16": "Mature 17+",
            "Q17": "United States",
        }
        return {
            entity_id: {"labels": {"en": {"value": label}}}
            for entity_id, label in values.items()
        }

    def test_builds_complete_partial_record(self):
        record = build_record(self.entity(), self.labels(), "en")

        self.assertEqual(record["id"], "example-game-2020")
        self.assertEqual(record["platforms"], ["PC"])
        self.assertEqual(record["developers"], ["Example Studio"])
        self.assertEqual(record["genres"], ["Action game"])
        self.assertEqual(record["modes"], ["Single-player"])
        self.assertEqual(record["ratings"][0]["value"], "M")
        self.assertEqual(
            record["releases"],
            [
                {
                    "date": "2020-02-03",
                    "platforms": ["PC"],
                    "regions": ["United States"],
                }
            ],
        )
        self.assertEqual(record["identifiers"][1]["value"], "123")
        self.assertIsNone(record["assets"]["icon"])
        self.assertEqual(record["assets"]["screenshots"], [])

    def test_prefers_ranked_claims_and_collects_qualifier_entities(self):
        entity = self.entity()
        entity["claims"]["P178"].append(self.entity_statement("Q18", "preferred"))

        self.assertEqual(
            set(collect_referenced_entity_ids(entity)),
            {"Q10", "Q11", "Q12", "Q13", "Q14", "Q15", "Q16", "Q17", "Q18"}
            - {"Q10"},
        )

    def test_resolves_existing_wikidata_relationships_only(self):
        entity = self.entity()
        entity["claims"]["P155"] = [self.entity_statement("Q20")]
        entity["claims"]["P156"] = [
            self.entity_statement("Q21"),
            self.entity_statement("Q22"),
        ]

        record = build_record(
            entity,
            self.labels(),
            "en",
            {"Q20": "earlier-game-2019", "Q21": "later-game-2021"},
        )

        self.assertEqual(record["predecessor"], "earlier-game-2019")
        self.assertIsNone(record["successor"])

    def test_falls_back_to_multilingual_wikidata_label(self):
        entities = {"Q1": {"labels": {"mul": {"value": "Xbox"}}}}

        self.assertEqual(label_for("Q1", entities, "en"), "Xbox")


if __name__ == "__main__":
    unittest.main()
