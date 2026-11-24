from pathlib import Path
from climate_domino.config import load_settings
from climate_domino.domain.chain import CHAIN
def test_settings_load_and_validate():
    settings = load_settings(Path(__file__).parents[1])
    assert settings.random_seed == 473
    assert settings.climatology_base == (1981, 2010)
def test_chain_is_ordered():
    assert [link.number for link in CHAIN] == list(range(7))
    assert CHAIN[0].supplementary
