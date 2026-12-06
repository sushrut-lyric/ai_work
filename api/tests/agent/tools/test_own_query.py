# Tests for the pure part of compare_with_query: the query must be the one the builder pasted.
from api.agent.tools.own_query import pasted, squash

ASKED = """Here is my SQL:

SELECT carrier,
       count(*)   AS n
FROM   rates
GROUP  BY carrier;
"""


def test_spaces_and_line_breaks_do_not_matter() -> None:
    assert pasted("select carrier, count(*) AS n from rates group by carrier", ASKED) is False
    assert pasted("SELECT carrier, count(*) AS n FROM rates GROUP BY carrier", ASKED) is True
    assert squash("a \n\t b ;") == "a b"


def test_a_query_the_builder_did_not_paste_is_refused() -> None:
    assert pasted("SELECT carrier FROM rates", "Price each carrier.") is False
    assert pasted("", ASKED) is False
