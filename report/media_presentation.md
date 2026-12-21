# Media Presentation Script

## Title

**From the Moon to the Kitchen? What the Data Can—and Cannot—Show About Climate and Food Prices**

**Audience:** general audience, media, and technical critics  
**Length:** about 8–10 minutes, followed by questions  
**Rule for every slide:** show the data period, sample size, uncertainty, and source/result ID. Use the registered figures and tables; do not make a map or animation imply causation.

## Opening (spoken, 35 seconds)

“Imagine opening the kitchen cupboard after a drought or flood and wondering whether a climate signal far away had anything to do with the price of dinner. A more surprising version asks whether the Moon could be involved. That is a striking question, but a striking question is not evidence. We tested the proposed links one by one, from lunar timing and ENSO to rainfall, crops, international prices, and Pakistan food inflation. The key result is not one dramatic domino chain. It is a map of where the evidence appears, where it weakens, and what this dataset cannot tell us.”

## Slide 1 — The question, not the conclusion

**Visual:** one clean pathway diagram: lunar nodal phase? → ENSO → regional rainfall → crop yields → international benchmarks → Pakistan food CPI. Put a question mark on every arrow. Add a side panel: “association ≠ causation.”

**Say:** “The arrows are research questions. Each link needs its own evidence. A relationship at one link does not prove that a shock travelled through every link after it.”

**Evidence note:** ENSO rainfall teleconnections vary by region and season; they are not a uniform worldwide rainfall switch ([Curtis & Adler, 2008](https://doi.org/10.1111/j.1749-8198.2008.00105.x)).

## Slide 2 — What we measured

**Visual:** compact data strip with actual coverage: lunar SST 1871–2015; GPCC rainfall 1981–2026; Pakistan food CPI 2008–2026; FAOSTAT crops through 2024. Mark the shorter overlap for the price chain.

**Say:** “We combined public climate, crop, commodity, and price series. The rainfall source changed from proposed CHIRPS to GPCC because the CHIRPS download was incomplete. GPCC gives us a consistent monthly gauge-based grid at half-degree resolution, which is useful for regional patterns but too coarse for some local exposure questions. The national food CPI starts much later than rainfall, and the crop data are annual.”

**Caveat on screen:** “Different time scales and coverage; no annual data upsampled to monthly.”

## Slide 3 — The Moon test

**Visual:** use `F-LUN-01` and a large callout: “145 winters ≈ 7.8 lunar cycles.” Show primary contrast −0.014 °C; adjusted q = 0.907. Keep the nominal directional result small and label it exploratory/adjusted q = 0.088.

**Say:** “A 2018 paper proposed that selected lunar tide-years line up with ENSO timing. In our primary historical sea-surface-temperature test, the six target tide-years were essentially indistinguishable from the remaining years. A directional statistic looked more suggestive before correction, but it did not pass the planned multiple-test threshold. And although there are 145 winters, they span fewer than eight cycles of an 18.6-year rhythm. We do not have evidence for a lunar ENSO forecast.”

**Evidence note:** Yasuda (2018) is the hypothesis being tested, not a settled causal mechanism ([paper](https://doi.org/10.1038/s41598-018-33526-4)); limited cycles complicate inference ([Ray, 2007](https://doi.org/10.1175/JCLI4193.1)).

## Slide 4 — ENSO and rainfall: place and season matter

**Visual:** use `F-GLB-01` beside `F-EDA-04`; highlight Rabi and Kharif separately. Put the estimate +15.28 mm per °C RONI and q = 0.034 beside national Rabi; label it “association, not causal effect.”

**Say:** “This is where we found our clearest Pakistan climate result: warmer preceding-season RONI was associated with wetter national Rabi rainfall in this sample. We did not find robust Kharif slopes, and ENSO episode labels did not reliably warn of our drought or wet-rainfall outcomes. Three of ten exploratory global region-season omnibus tests were significant, but no pairwise phase comparisons survived correction. That is a reason to investigate regional patterns, not to announce a global rule.”

## Slide 5 — Rainfall is not a crop loss, and a wet month is not a flood record

**Visual:** `F-EDA-07` with “0/18 Pakistan crop tests” and “0/18 global crop tests survive FDR”; show the drought/flood exposure counts (`n=4` drought years, `n=2` flood years in Pakistan crop comparisons). Add a small definition card for SPI-3.

**Say:** “SPI-3 summarizes precipitation over three months relative to a reference distribution. It is a meteorological drought indicator, not a measurement of crop water stress or river flooding. Our annual crop comparisons found no results surviving correction, but the exposure groups are small and annual national totals blur crop calendars and local damage. So the correct conclusion is that this analysis did not detect robust aggregate yield differences—not that climate has no agricultural effects.”

**Evidence note:** WMO drought guidance describes SPI as a precipitation index with multiple timescales ([WMO/GWP handbook](https://www.weather.gov/media/tbw/drought/WMO-GWP_Handbook_of_Drought_Indicators_and_Indices_2016.pdf)); FAOSTAT distinguishes harvested production, area, and yield ([metadata](https://data.fao.org/catalog/iso/d24a448b-3b62-4c09-8c1d-4a39bb599876)).

## Slide 6 — From world prices to Pakistan food inflation

**Visual:** use `F-IRF-01` only with its uncertainty visible and a bold diagnostic caveat. Add a concise CPI-series timeline showing the World Bank/PBS source boundary in 2025-04 and seven missing item-annexure months.

**Say:** “Some rainfall and international price series have lagged correlations with Pakistan food CPI. Correlation at a lag does not prove pass-through. International prices are dollar benchmarks, not the prices a family pays in a Pakistani market. Exchange rates, transport and energy costs, policy, and domestic market conditions can intervene. Our item-level price timing question could not be tested for seven missing PBS annexure months. The Pakistan VAR also fails residual whiteness and normality diagnostics, so its impulse responses are model-dependent and should not be treated as causal effects.”

## Slide 7 — Does climate help forecast food inflation?

**Visual:** use `F-FCST-01` and `F-FCST-02`. Put the benchmark in every label. Show the 76 common origins and four horizons. Main callout: “Better than seasonal-naive at 1–6 months; no significant gain over SARIMA or controls-only at any horizon.”

**Say:** “The climate-plus-controls model beat a seasonal-naive forecast at one, three, and six months in this evaluation. The more demanding comparisons are against SARIMA, which models inflation history, and an exploratory controls-only SARIMAX. Neither comparison shows a significant gain at any tested horizon. The direct controls-only ablation is post-hoc and exploratory, but it gives us no evidence that adding the climate block improved forecasts in this sample.”

## Slide 8 — What we can responsibly say

**Visual:** three columns: **Supported in this sample** / **Not established** / **Next evidence needed**.

**Say:** “We found a season-specific Pakistan ENSO–rainfall association and selected global regional rainfall signals. We did not establish the full chain from the Moon to a household food bill, a reliable ENSO drought warning for Pakistan, robust aggregate crop or global commodity responses, or climate’s incremental forecast value over SARIMA. The next useful evidence is better crop-area-weighted local exposure, complete item-level market prices, more forecast origins with real-time predictor archives, and stronger causal designs for price attribution. The controls-only comparison has now been run as a post-hoc exploratory ablation; it showed no significant incremental climate-block forecast gain in this sample. The honest headline is: climate signals are uneven, and the chain breaks where the evidence runs out.”

## Closing sentence

“The Moon-to-kitchen story earned our attention; only the measured links earned our conclusions.”

## Terms to use in the interview

| Use | Avoid |
|---|---|
| “was associated with” | “caused” / “drove” |
| “we did not detect a robust effect in this sample” | “there is no effect” |
| “meteorological drought indicator (SPI-3)” | “crop drought” unless crop impacts were measured |
| “wet-rainfall proxy” | “flood forecast” |
| “international benchmark price” | “Pakistan grocery price” |
| “climate-plus-controls forecast model” | “climate forecast model” without noting the bundled controls |
| “selected event chronology” | “flood impact estimate” |

## Likely tough questions and concise answers

**Did the Moon cause food prices to rise?**  
No. The primary lunar composite did not support the proposed ENSO timing pattern after the planned test, and the project does not identify causal effects along the food-price chain.

**Why include the Moon at all?**  
Because a published paper proposed a testable pattern. We treated it as a supplementary hypothesis and reported the null primary result and low number of independent cycles.

**Does the project show that ENSO predicts Pakistan floods?**  
No. It tested rainfall-based drought and wetness indicators and a few sourced event markers. Those are not a hydrological flood forecast evaluation.

**If the crop results are null, does that disprove climate impacts on crops?**  
No. Annual aggregate data and small event counts have limited power to detect crop-, season-, and location-specific responses.

**Why should anyone care if SARIMAX did not beat SARIMA?**  
That is an informative result: it prevents claiming that the tested climate-plus-control predictors added demonstrated forecasting value beyond the inflation series' own time structure.

**Is this causal evidence?**  
No. These are observational associations and forecast comparisons. A causal claim would require a design that addresses confounding and identifies a defensible exogenous shock or other identification strategy.

## Presenter checklist

- Use the results and figures registered in `results/registry.json`; keep result IDs available in speaker notes.
- Display actual sample period and usable `n` on every quantitative slide. For the lunar result, include effective cycles, not just winters.
- Show intervals and diagnostics where available; do not crop away uncertainty.
- Distinguish nominal p-values from BH-adjusted q-values.
- Keep the null results and missing-data limits in the main story, not only in backup slides.
- Do not claim “first study,” “publishable,” or “caused by climate” based on the targeted search or current design.
