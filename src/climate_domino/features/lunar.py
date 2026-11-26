"""Pure tide-year, phase-surrogate, and ephemeris calculations."""
from __future__ import annotations
import numpy as np
import pandas as pd
from scipy.signal import find_peaks

def assign_yasuda_tide_year(years, epoch_year: float, period_years: float, djf_offset: float) -> pd.DataFrame:
    """Apply Yasuda's floor-based DJF tide-year definition to January-centered winter years."""
    y=np.asarray(years,dtype=int)
    i=np.ceil((y+1.0-epoch_year-djf_offset)/period_years).astype(int)-1
    maximum=np.floor(epoch_year+period_years*i+djf_offset).astype(int)
    tide=y-maximum
    return pd.DataFrame({"year":y,"cycle_index":i,"maximum_tide_year":maximum,"tide_year":tide})

def phase_randomized_surrogates(values, n_surrogates: int, seed: int) -> np.ndarray:
    """Return real Fourier phase-randomized surrogates preserving the periodogram and mean."""
    x=np.asarray(values,dtype=float)
    if x.ndim!=1 or len(x)<4 or not np.isfinite(x).all():
        raise ValueError("Surrogate input must be a finite one-dimensional series of length >=4")
    if n_surrogates<1:
        raise ValueError("n_surrogates must be positive")
    centered=x-x.mean(); spectrum=np.fft.rfft(centered); amplitude=np.abs(spectrum)
    rng=np.random.default_rng(seed); phase=rng.uniform(0,2*np.pi,size=(n_surrogates,len(spectrum)))
    phase[:,0]=0.0
    if len(x)%2==0: phase[:,-1]=0.0
    randomized=amplitude[None,:]*np.exp(1j*phase)
    randomized[:,0]=spectrum[0]
    if len(x)%2==0: randomized[:,-1]=spectrum[-1]
    return np.fft.irfft(randomized,n=len(x),axis=1)+x.mean()

def astronomical_lunar_cycles(start: str, end: str, step_hours: int, min_peak_distance_years: int, peak_prominence_deg: float):
    """Estimate the nodal period from ascending-node longitude and declination standstills using PyEphem."""
    import ephem
    if step_hours<=0 or 24%step_hours:
        raise ValueError("step_hours must be a positive divisor of 24")
    dates=pd.date_range(start,end,freq=f"{step_hours}h")
    moon=ephem.Moon(); dec=np.empty(len(dates)); lat=np.empty(len(dates)); lon=np.empty(len(dates))
    for j,stamp in enumerate(dates):
        moon.compute(ephem.Date(stamp.to_pydatetime()))
        dec[j]=np.degrees(float(moon.dec)); lat[j]=float(moon.hlat); lon[j]=float(moon.hlong)
    declination=pd.Series(dec,index=dates,name="geocentric_declination_deg")
    latrad=np.asarray(lat); lonrad=np.asarray(lon)
    ix=np.flatnonzero((latrad[:-1]<0)&(latrad[1:]>=0))
    event_dates=[]; event_lon=[]
    for j in ix:
        fraction=-latrad[j]/(latrad[j+1]-latrad[j])
        dt=dates[j]+(dates[j+1]-dates[j])*float(fraction)
        delta=(lonrad[j+1]-lonrad[j]+np.pi)%(2*np.pi)-np.pi
        event_dates.append(dt); event_lon.append(lonrad[j]+float(fraction)*delta)
    if len(event_dates)<100:
        raise ValueError("Too few ascending-node events for a stable nodal-period estimate")
    normalized=np.mod(np.asarray(event_lon),2*np.pi); unwrapped=np.unwrap(normalized)
    t=pd.DatetimeIndex(event_dates)
    year_coord=t.year.to_numpy(dtype=float)+(t.dayofyear.to_numpy()-1)/365.2425
    slope_deg_per_year=np.polyfit(year_coord,np.degrees(unwrapped),1)[0]
    node_period=360.0/abs(float(slope_deg_per_year))
    nodes=pd.DataFrame({"node_date":t,"ascending_node_longitude_deg":np.degrees(normalized)%360,"unwrapped_node_longitude_deg":np.degrees(unwrapped)})
    annual=declination.abs().resample("YS").max()
    peak_ix,_=find_peaks(annual.to_numpy(),distance=min_peak_distance_years,prominence=peak_prominence_deg)
    annual_rows=[]
    for j in peak_ix:
        year=int(annual.index[j].year); window=declination.loc[str(year)]
        date=window.abs().idxmax()
        annual_rows.append({"standstill_year":year,"peak_date":date,"max_abs_declination_deg":float(abs(window.loc[date]))})
    standstills=pd.DataFrame(annual_rows)
    if len(standstills)<3:
        raise ValueError("Too few major standstill peaks for period cross-check")
    peak_years=standstills.peak_date.dt.year.to_numpy()+((standstills.peak_date.dt.dayofyear.to_numpy()-1)/365.2425)
    standstill_period=float(np.mean(np.diff(peak_years)))
    summary={"node_longitude_period_years":node_period,"standstill_interval_mean_years":standstill_period,"standstill_interval_sd_years":float(np.std(np.diff(peak_years),ddof=1)),"n_ascending_node_events":int(len(nodes)),"n_major_standstills":int(len(standstills)),"declination_sampling_hours":int(step_hours)}
    return nodes,standstills,summary
