import numpy as np
import pandas as pd
from climate_domino.features.lunar import assign_yasuda_tide_year, phase_randomized_surrogates
from climate_domino.data.sources.enso_long import parse_noaa_long_nino34, parse_stahle_soi_proxy

def test_yasuda_phase_uses_verified_epoch_and_djf_offset():
    got=assign_yasuda_tide_year([1968,1969,1970,1987,1988],1969.25,18.613,.458)
    assert got.tide_year.tolist()==[17,0,1,18,0]
    assert got.maximum_tide_year.tolist()==[1951,1969,1969,1969,1988]

def test_phase_randomization_is_seeded_and_preserves_spectrum_and_mean():
    x=np.sin(np.arange(101)*2*np.pi/18.6)+.2*np.cos(np.arange(101)*2*np.pi/4)
    a=phase_randomized_surrogates(x,4,473); b=phase_randomized_surrogates(x,4,473)
    assert np.array_equal(a,b)
    assert np.allclose(a.mean(axis=1),x.mean())
    assert np.allclose(np.sort(np.abs(np.fft.rfft(a[0]))),np.sort(np.abs(np.fft.rfft(x))))

def test_noaa_long_nino_parser_keeps_missing_month_as_nan(tmp_path):
    p=tmp_path/"nino.txt"; p.write_text("1870 1870\n1870 " + " ".join(["0.1"]*9+["-99.99"]*3) + "\n",encoding="utf-8")
    out=parse_noaa_long_nino34(p,-99.99)
    assert len(out)==12 and out.nino34_c.notna().sum()==9

def test_stahle_proxy_parser_retains_na_years(tmp_path):
    p=tmp_path/"proxy.txt"; p.write_text("# Data:\nage\tsoi\tsoi_obs\n1706\t-1.2\tNA\n1707\tNA\tNA\n",encoding="utf-8")
    out=parse_stahle_soi_proxy(p)
    assert out.index.tolist()==[1706,1707] and np.isnan(out.soi_proxy.loc[1707])
