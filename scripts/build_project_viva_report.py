from __future__ import annotations
import json, re
from pathlib import Path
from xml.sax.saxutils import escape
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, PageBreakIfNotEmpty, KeepTogether, Flowable
from reportlab.platypus.tableofcontents import TableOfContents
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'report'/'project_viva_preparation_guide.pdf'
REG=ROOT/'results'/'registry.json'
ACCENT=colors.HexColor('#167C80'); INK=colors.HexColor('#14232E'); MUTED=colors.HexColor('#526675'); PALE=colors.HexColor('#EDF4F5'); GRID=colors.HexColor('#D7E1E5'); GOLD=colors.HexColor('#E3A94B')
font_dir=Path(__import__('matplotlib').get_data_path())/'fonts'/'ttf'
for name,file in [('DV','DejaVuSans.ttf'),('DVB','DejaVuSans-Bold.ttf'),('DVI','DejaVuSans-Oblique.ttf'),('DVM','DejaVuSansMono.ttf')]: pdfmetrics.registerFont(TTFont(name,str(font_dir/file)))
s=getSampleStyleSheet()
s.add(ParagraphStyle(name='BodyX',fontName='DV',fontSize=8.5,leading=12,textColor=INK,spaceAfter=5,splitLongWords=1,allowWidows=0,allowOrphans=0))
s.add(ParagraphStyle(name='SmallX',parent=s['BodyX'],fontSize=7,leading=9,textColor=MUTED,spaceAfter=3))
s.add(ParagraphStyle(name='H1X',fontName='DVB',fontSize=17,leading=21,textColor=INK,spaceBefore=11,spaceAfter=7,keepWithNext=1))
s.add(ParagraphStyle(name='H2X',fontName='DVB',fontSize=12,leading=15,textColor=ACCENT,spaceBefore=9,spaceAfter=5,keepWithNext=1))
s.add(ParagraphStyle(name='H3X',fontName='DVB',fontSize=9.4,leading=12,textColor=INK,spaceBefore=6,spaceAfter=3,keepWithNext=1))
s.add(ParagraphStyle(name='TableX',fontName='DV',fontSize=6.5,leading=8.2,textColor=INK,splitLongWords=1))
s.add(ParagraphStyle(name='TableHeadX',fontName='DVB',fontSize=6.5,leading=8.2,textColor=colors.white,splitLongWords=1))
s.add(ParagraphStyle(name='CaptionX',fontName='DVI',fontSize=7,leading=9,textColor=MUTED,spaceBefore=4,spaceAfter=8))
s.add(ParagraphStyle(name='QuestionX',fontName='DVB',fontSize=9.3,leading=12.5,textColor=ACCENT,spaceBefore=7,spaceAfter=3,keepWithNext=1))
s.add(ParagraphStyle(name='AnswerX',parent=s['BodyX'],leftIndent=9,spaceAfter=6))
s.add(ParagraphStyle(name='TOCHeadingX',fontName='DVB',fontSize=19,leading=24,textColor=INK,spaceAfter=10))
TRANS=str.maketrans({'\u2010':'-','\u2011':'-','\u2012':'-','\u2013':'-','\u2014':'-','\u2212':'-','\u2192':'->','\u2264':'<=','\u2265':'>=','\u00b1':'+/-','\u00d7':'x','\u2026':'...'})
def plain(t): return str(t).translate(TRANS)
def markup(t):
 t=escape(plain(str(t)))
 t=re.sub(r'`([^`]+)`',r'<font name="DVM" size="7.4">\1</font>',t)
 t=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',t)
 t=re.sub(r'\*(.+?)\*',r'<i>\1</i>',t)
 t=re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)',r'<link href="\2" color="#167C80">\1</link>',t)
 return t
def P(t,style='BodyX'): return Paragraph(markup(t),s[style])
def tab(rows,widths,repeat=1):
 data=[[Paragraph(markup(v),s['TableHeadX' if i<repeat else 'TableX']) for v in row] for i,row in enumerate(rows)]
 t=Table(data,colWidths=widths,repeatRows=repeat,hAlign='LEFT',splitByRow=1)
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,repeat-1),INK),('ROWBACKGROUNDS',(0,repeat),(-1,-1),[colors.white,PALE]),('GRID',(0,0),(-1,-1),.35,GRID),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),4),('RIGHTPADDING',(0,0),(-1,-1),4),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]))
 return t
class ChainDiagram(Flowable):
 def __init__(self): super().__init__(); self.width=500; self.height=110
 def draw(self):
  c=self.canv; labels=['ENSO\nRONI','Rainfall\nSPI / drought','Crops\nyield','Food\nprices','CPI +\npolicy']; x0,w,gap,y,h=2,88,13,38,46
  c.setStrokeColor(ACCENT); c.setLineWidth(1.4)
  for i in range(4):
   x1=x0+i*(w+gap)+w+2; x2=x0+(i+1)*(w+gap)-3; c.line(x1,y+h/2,x2,y+h/2); c.line(x2-4,y+h/2+3,x2,y+h/2); c.line(x2-4,y+h/2-3,x2,y+h/2)
  for i,label in enumerate(labels):
   x=x0+i*(w+gap); c.setFillColor(PALE); c.setStrokeColor(GRID); c.roundRect(x,y,w,h,7,fill=1,stroke=1)
   a,b=label.split('\n'); c.setFillColor(INK); c.setFont('DVB',8); c.drawCentredString(x+w/2,y+26,a); c.setFillColor(MUTED); c.setFont('DV',7); c.drawCentredString(x+w/2,y+12,b)
  c.setDash(3,2); c.setStrokeColor(GOLD); c.line(46,y+h+2,46,y+h+18); c.setDash(); c.setFillColor(MUTED); c.setFont('DV',6.6); c.drawString(50,y+h+14,'Lunar phase (supplementary)')
  c.setDash(2,2); c.setStrokeColor(colors.HexColor('#8A6BA8')); c.line(395,y-3,395,11); c.setDash(); c.setFillColor(MUTED); c.drawCentredString(395,2,'FX / oil / world prices')
class VivaDoc(BaseDocTemplate):
 def __init__(self,path):
  super().__init__(path,pagesize=A4,leftMargin=48,rightMargin=48,topMargin=50,bottomMargin=44,title='Climate Domino - Project Viva Preparation Guide',author='DS-473 Project Team',subject='Methods, data, findings and viva preparation')
  self.addPageTemplates([PageTemplate(id='main',frames=Frame(self.leftMargin,self.bottomMargin,self.width,self.height,id='normal',leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0),onPage=self.page_art)])
  self.hcount=0
 def page_art(self,c,doc):
  w,h=A4; c.saveState()
  if doc.page==1:
   c.setFillColor(INK); c.rect(0,0,w,h,fill=1,stroke=0); c.setFillColor(colors.HexColor('#173746')); c.circle(w-20,h-10,190,fill=1,stroke=0); c.setStrokeColor(colors.HexColor('#2C7D7E'))
   for r in (90,125,160,195): c.circle(w-40,h-30,r,fill=0,stroke=1)
   c.setFillColor(colors.HexColor('#70D5C6')); c.roundRect(49,h-112,54,4,2,fill=1,stroke=0); c.setFont('DVB',9); c.drawString(49,h-145,'DS-473  |  TIME SERIES ANALYSIS')
   c.setFillColor(colors.white); c.setFont('DVB',27); c.drawString(49,h-205,'FROM THE MOON'); c.drawString(49,h-241,'TO THE KITCHEN')
   c.setFillColor(colors.HexColor('#C1D1DA')); c.setFont('DV',11); c.drawString(50,h-278,'Climate, rainfall, agriculture, food prices and inflation'); c.drawString(50,h-296,'A comprehensive project and viva preparation guide')
   c.setFillColor(colors.HexColor('#70D5C6')); c.setFont('DVB',8.5); c.drawString(50,150,'PROJECT SNAPSHOT'); c.setFillColor(colors.HexColor('#C1D1DA')); c.setFont('DV',8); c.drawString(50,132,'Pakistan core analysis | Global comparison | Supplementary lunar replication'); c.drawString(50,116,'Series-specific data end dates | Report snapshot: 27 November 2026'); c.setStrokeColor(colors.HexColor('#35515D')); c.line(50,93,w-50,93); c.setFont('DV',7.5); c.setFillColor(colors.HexColor('#96AAB6')); c.drawString(50,75,'Built from the repository report, registered results, manifest and verification records')
  else:
   c.setFillColor(ACCENT); c.rect(0,h-5,w,5,fill=1,stroke=0); c.setFillColor(MUTED); c.setFont('DVB',7.2); c.drawString(48,h-29,'DS-473 | CLIMATE DOMINO'); c.setFont('DV',7.2); c.drawRightString(w-48,h-29,'Project viva preparation guide'); c.setStrokeColor(GRID); c.line(48,34,w-48,34); c.setFillColor(MUTED); c.setFont('DV',7); c.drawString(48,22,'Sources: report.md | data/MANIFEST.md | results/registry.json'); c.drawRightString(w-48,22,f'Page {doc.page}')
  c.restoreState()
 def afterFlowable(self,f):
  if not isinstance(f,Paragraph): return
  lev={'H1X':0,'H2X':1,'H3X':2}.get(f.style.name)
  if lev is None:return
  self.hcount+=1; key=f'h-{self.hcount}'; title=plain(f.getPlainText()); self.canv.bookmarkPage(key)
  try:self.canv.addOutlineEntry(title,key,level=lev,closed=False)
  except ValueError:pass
  self.notify('TOCEntry',(lev,title,self.page,key))
def add_toc(story):
 story.append(Paragraph('Contents',s['TOCHeadingX']))
 rows=[['Section','What it contains'],
 ['Viva in one minute','Project pitch, key outcomes and headline caveats'],
 ['Project purpose and research map','Problem, scope, chain and RQ1-RQ5'],
 ['Data and source inventory','Exact data families, URLs, features, coverage and blockers'],
 ['How the project was done','Phases 0-13, methods and feature definitions'],
 ['Formal final report','Results by RQ, figures, case studies, limitations and conclusion'],
 ['Results reference','Forecast metrics and key registered results'],
 ['Viva preparation','26 questions with defensible answers'],
 ['Appendix A','Actual processed series coverage'],
 ['Appendix B','All registered result IDs and payloads'],
 ['Appendix C-D','Glossary, verified literature, reproducibility instructions']]
 story += [tab(rows,[150,348]),PageBreakIfNotEmpty()]

def add_md_report(story,registry):
 lines=(ROOT/'report'/'report.md').read_text(encoding='utf-8').splitlines(); i=0
 while i<len(lines):
  raw=lines[i].strip()
  if not raw or raw=='---': i+=1; continue
  if raw.startswith('# From the Moon') or raw.startswith('**DS-473') or raw.startswith('**Data cut-off'): i+=1; continue
  if raw in ('## References','## Appendix A. Diagnostic inventory','## Appendix B. Data dictionary'): break
  if raw.startswith('|'):
   block=[]
   while i<len(lines) and lines[i].strip().startswith('|'): block.append(lines[i].strip()); i+=1
   rows=[]
   for line in block:
    if re.match(r'\|\s*:?-{2,}',line): continue
    rows.append([x.strip() for x in line.strip('|').split('|')])
   if rows and len(rows[0])<=4:
    widths={2:[210,285],3:[88,190,217],4:[85,154,125,131]}.get(len(rows[0]))
    if widths: story += [tab(rows,widths),Spacer(1,7)]
   continue
  m=re.match(r'!\[(.*?)\]\((.*?)\)',raw)
  if m:
   alt,path=m.groups(); ip=(ROOT/'report'/path).resolve()
   if ip.is_file():
    story.append(KeepTogether([Image(str(ip),width=498,height=330,kind='proportional'),P(alt,'CaptionX')]))
    fm=re.search(r'F-[A-Z]+-\d+',alt)
    if fm and fm.group() in registry:
     meta=registry[fm.group()].get('params',{}); note=meta.get('source_note',''); take=meta.get('takeaway','')
     if note or take: story.append(P(f'Source: {note} Takeaway: {take}','SmallX'))
    story.append(Spacer(1,5))
   else: story.append(P(f'Figure asset unavailable in repository: {alt}','SmallX'))
   i+=1; continue
  h=re.match(r'(#{2,4})\s+(.*)',raw)
  if h: story.append(Paragraph(markup(h.group(2)),s[{2:'H1X',3:'H2X',4:'H3X'}[len(h.group(1))]])); i+=1; continue
  if raw.startswith('**') and raw.endswith('**'): story.append(P(raw,'SmallX')); i+=1; continue
  if raw.startswith('-') or re.match(r'\d+\.\s',raw):
   items=[]
   while i<len(lines):
    it=lines[i].strip()
    if it.startswith('-'): items.append(P(it[1:].strip()))
    elif re.match(r'\d+\.\s',it): items.append(P(re.sub(r'^\d+\.\s*','',it)))
    else: break
    i+=1
   story.append(Table([[P('•'),x] for x in items],colWidths=[14,484],style=TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),1),('RIGHTPADDING',(0,0),(-1,-1),1),('TOPPADDING',(0,0),(-1,-1),0),('BOTTOMPADDING',(0,0),(-1,-1),2)])))
   story.append(Spacer(1,3)); continue
  story.append(P(raw)); i+=1

def add_brief(story):
 story += [Paragraph('Viva in one minute',s['H1X']),P("This project tests whether a proposed climate and macroeconomic sequence is visible in time-series evidence: ENSO, rainfall and drought, crop outcomes, food prices, inflation and Pakistan's policy rate. Pakistan is the primary case; global rainfall/crop/commodity comparisons follow; the 18.6-year lunar nodal cycle is supplementary."),P("The central result is selective, not a complete domino chain. Preceding-season ENSO is positively associated with Pakistan Rabi rainfall (+15.28 mm per RONI degree C; BH q=0.034). The Kharif result and ENSO drought/wet warning tests are not robust. Global rainfall differs across ENSO episode groups in 3 of 10 region-seasons after correction. Annual crop and global commodity-lag tests are null after FDR. The primary lunar contrast is null (-0.014 degree C; q=0.907). Climate-plus-controls SARIMAX beats seasonal-naive at some horizons, but not univariate SARIMA at any horizon."),P("Viva-safe conclusion: selected seasonal and regional associations exist, but these data do not show that climate or lunar variation caused Pakistan food inflation. VAR residual diagnostics fail; item-level PBS prices have gaps; climate and macro controls are bundled in the main forecast model."),Paragraph('Five findings to remember',s['H2X'])]
 facts=['Pakistan Rabi rainfall: +15.28 mm per RONI degree C, q=0.034; 90 seasonal observations across 46 years.','Pakistan Kharif: national slope -10.37 mm per RONI degree C, q=0.689; none of 8 regional slopes survive FDR.','Global rainfall: 3 of 10 episode-level region-season omnibus tests pass BH; no pairwise contrast passes.','Annual crop yields, global commodity ENSO lags and the lunar primary composite are not supported after correction.','Forecast: climate-plus-controls improves on seasonal naive at 1/3/6 months, but not significantly versus univariate SARIMA at any of four horizons.']
 story.append(Table([[P('•'),P(x)] for x in facts],colWidths=[14,484],style=TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),1),('RIGHTPADDING',(0,0),(-1,-1),1),('TOPPADDING',(0,0),(-1,-1),1),('BOTTOMPADDING',(0,0),(-1,-1),3)])))
 story += [P('Snapshot: STATUS.md marks Phases 0-13 passed. The final suite had 51 passing tests. The final ordered audit verified hash-matched cached outputs; it was not an empty-artifact rebuild. This guide supplements the formal report, registry and source code.','SmallX'),PageBreakIfNotEmpty()]
def add_project_map(story):
 story += [Paragraph('Project purpose and research map',s['H1X']),P("The project examines a familiar claim: climate variability may affect rainfall and harvests, then food prices and inflation. The practical problem is to identify which links show evidence, how they vary by region and season, whether macroeconomic controls provide competing explanations, and whether climate features add forecast value. Pakistan is analyzed in depth and compared with selected global regions."),P("The Moon is an engaging title hook, not an assumed climate driver. The 18.6-year nodal cycle is an exploratory replication, with surrogate tests, multiple-testing correction, a sensitivity proxy and a short descriptive holdout."),ChainDiagram(),P('Figure: research chain and controls. Links are hypotheses to test, not proof of transmission.','CaptionX'),Paragraph('Research questions',s['H2X'])]
 qs=[['Question','Project question'],['RQ1','Is the 18.6-year lunar nodal tidal cycle associated with ENSO timing?'],['RQ2','How are ENSO phases associated with rainfall, drought and wet/flood indicators across regions?'],['RQ3','Are global climate variations associated with crop yields and international food prices?'],['RQ4','How do climate indicators align with Pakistan rainfall, crop production, food inflation and policy rates?'],['RQ5','Do climate indicators improve Pakistan food-inflation forecasts over conventional time-series baselines?']]
 story += [tab(qs,[52,446]),Paragraph('Project design and scope',s['H2X']),P('The analysis prioritizes the Pakistan core chain, then global comparisons, then supplementary lunar analysis. The coded chain is lunar cycle, ENSO, rainfall/drought, floods/river flow, crops, food prices, CPI/policy rate. Annual crop observations stay annual; they are never interpolated into monthly data. The policy rate is Pakistan-only.'),PageBreakIfNotEmpty()]
def add_sources(story):
 story += [Paragraph('Data and source inventory',s['H1X']),P('This catalogue describes the actual data families and analysis features. Actual end dates vary by series. The full raw-file manifest includes download date, terms note, units, frequency, coverage, row/missingness fields, quirks and SHA-256 for each raw asset; the PDF does not replace data/MANIFEST.md.'),Paragraph('Datasets used or retained as evidence',s['H2X'])]
 rows=[['Dataset / raw asset','Actual coverage','Features and analytical role','Source / notes'],
 ['NOAA CPC RONI/ONI ASCII files','Monthly, Jan 1950-Sep 2026','Centered 3-month overlapping SST anomalies in deg C; RONI primary ENSO predictor, ONI comparison; phase thresholds/persistence are configured.','cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt and oni.ascii.txt; NOAA public data.'],
 ['HadSST4 ensemble median NetCDF','Monthly Jan 1850-Oct 2026','Gridded SST; Nino 3.4 anomaly and modern-period comparison; OGL v3.','metoffice.gov.uk/hadobs/hadsst4/data/download.html'],
 ['NOAA PSL long Nino 3.4 ASCII','Valid monthly Jan 1870-Sep 2026; 1,884 rows, 3 sentinels','HadISST-based anomaly; DJF sample 1871-2015 and descriptive holdout 2016-2026; sentinel months excluded.','psl.noaa.gov/data/timeseries/month/data/nino34.long.anom.data'],
 ['DWD GPCC Monthly v2025; 0.5 deg','Global land monthly Jan 1981-Aug 2026; 29 NetCDF packages + MD5 sidecars','Primary precipitation mm/month; separate infill sensitivity; gauge counts/cell coverage; area-weighted region means, anomalies and SPI.','https://opendata.dwd.de/climate_environment/GPCC/GPCC_Precipitation_Analysis_Monthly/Version_2025/050_degree/; DOI 10.5676/DWD_GPCC/MONTHLY_V2025_050'],
 ['CHIRPS v3 monthly Pakistan cutouts','184 windows retained; incomplete, not primary rainfall','0.05-deg official COG cutouts. Network timeouts prevented complete panel; never blended with GPCC. Natural Earth admin boundaries support Pakistan regions.','https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/cogs/; CC BY 4.0, DOI 10.15780/G2JQ0P. Natural Earth: https://naciscdn.org/10m/cultural/ne_10m_admin_1_states_provinces.zip'],
 ['FAOSTAT normalized Crops/Livestock bulk ZIP','Annual 1961-2024; selected Pakistan and World','Production, area harvested, yield; wheat(15), rice(27), maize(56), soybean(236), sugarcane(156), cotton(328); trailing 5-year yield anomalies.','https://bulks-faostat.fao.org/production/Production_Crops_Livestock_E_All_Data_(Normalized).zip; 4,209,110 source rows.'],
 ['World Bank Pink Sheet monthly workbook','Monthly Jan 1960-Oct 2026, 802 months x 71 series','Wheat/rice/maize/soybeans USD per metric ton; sugar USD/kg; Brent USD/barrel; log returns, YoY changes and controls.','https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Monthly.xlsx'],
 ['World Bank Inflation Database workbook','Country monthly/annual through Mar 2025','Headline and food CPI country measures; Pakistan food CPI index used to 2025-03; global series retained for context.','https://thedocs.worldbank.org/en/doc/1ad246272dbbc437c74323719506aa0c-0350012021/original/Inflation-data.xlsx'],
 ['PBS monthly reviews, CPI portal, food CPI extract','Pakistan aggregate food CPI Jul 2008-Oct 2026; PBS extension Apr 2025-Oct 2026','Food index base 2015-16=100, food/headline inflation rates; source tag marks WB/PBS boundary. Seven item annexure gaps prevent individual item timing.','https://www.pbs.gov.pk/price-statistics/; exact captured PBS PDF links and terms are itemized in data/MANIFEST.md.'],
 ['SBP exchange workbook and EasyData policy export','Monthly FX Jan 1957-Oct 2026; 194 irregular rate observations through 26 Oct 2026','PKR/USD average/returns; irregular target-rate event dates converted to monthly state from May 2015; rate-change flag.','https://www.sbp.org.pk/assets/document/IBF_Arch.xls; https://easydata.sbp.org.pk/ (policy export URL not retained).'],
 ['NOAA NCEI Stahle SOI reconstruction','Annual DJF 1706-1977; selected proxy 1706-1866, n=161','Pre-instrumental sensitivity for lunar tide-year replication; same proxy used by Yasuda, not independent validation.','https://www.ncei.noaa.gov/pub/data/paleo/treering/reconstructions/soi_recon-noaa.txt; DOI 10.25921/4m9h-fv47.'],
 ['Flood records / Natural Earth','Event dates Aug 2010, Aug 2022, Aug 2025; static boundaries','Documented event indicators; national and subregions. Dummies are not severity measures or treatment effects.','PMD FFD flood reports; NDMA; Natural Earth 10m admin-1.']]
 story += [tab(rows,[88,88,184,136]),Spacer(1,6),P('PBS item-price gaps: 2022-07, 2022-08, 2022-09, 2022-10, 2022-11, 2022-12 and 2024-02. The Feb 2024 URL serves a March-labelled PDF; the six 2022 URLs returned 404. No values were filled or borrowed. The aggregate CPI chain is retained, but perishable/staple pass-through is untestable.'),P('Source caveat: secondary EconomyOfPakistan API files were retained for audit but not silently merged as official primary series. User supplied the SBP policy export; its original portal download URL and terms were not captured. Full raw checksums and source licensing notes live in the manifest.','SmallX'),PageBreakIfNotEmpty()]
def add_workflow(story):
 story += [Paragraph('How the project was done: workflow',s['H1X']),P('Raw data are immutable; parsing/cleaning writes interim files; feature engineering produces merged monthly and annual Parquet tables; analysis writes tables, figures, models and metrics under results/; reporting/dashboard use stable IDs in results/registry.json. Library functions are pure where practical; pipelines orchestrate file I/O and stop on a failed gate.'),Paragraph('End-to-end stages',s['H2X'])]
 steps=[
 ('0 Setup/literature','Create typed Settings, dataset registry, schema, logger, result registry, loader/forecaster contracts, Makefile, run_all.py, tests, and a targeted verified literature review.'),
 ('1 Ingest/manifest','Acquire official NOAA, GPCC, FAOSTAT, World Bank, PBS, SBP and boundary sources. Record URLs, dates, terms, units, frequency, dates, rows/missingness, quirks and SHA-256. Keep blockers explicit.'),
 ('2 Clean/align/features','Standardize month-start monthly series; retain annual data separately; check duplicates, gaps and units; keep CPI provenance explicit. Build 550x74 monthly master, 768x15 annual master and 4,384-row regional rainfall/SPI panel.'),
 ('3 Pre-register','Write H1-H11 with test, direction, lag/window, correction family and exclusions before confirmatory analysis.'),
 ('4 EDA/STL','Review distributions, outliers, seasonality, correlation, events and decomposition. STL separates trend/12-month seasonal/remainder descriptively.'),
 ('5 Stationarity/links','Use ADF and KPSS (opposing nulls); prewhiten and cross-correlate; 125 lag tests and 15 circular-shift placebos; five AIC-primary/BIC-sensitivity Granger links; BH FDR across planned families.'),
 ('6 Pakistan VAR/IRF','Seven variables: RONI, rainfall anomaly, food CPI YoY, headline CPI YoY, policy rate, PKR/USD YoY, Brent YoY. AIC chose 6 lags (129 post-transform observations); BIC chose 1. Test stability, residuals, ordering sensitivity, block bootstrap IRFs and FEVD.'),
 ('7 Pakistan modules','Seasonal RONI/rainfall; SPI-3 drought episodes; ENSO hit/miss/false alarm; annual crop rank tests; 2010/2022/2025 flood CPI benchmark studies.'),
 ('8 Global module','Cosine-latitude-weighted GPCC for seven approximate boxes plus Pakistan; 1981-2010 calendar-month anomalies; episode-level ENSO composites; World yield and oil-controlled commodity-lag tests. Global tests are exploratory.'),
 ('9 Forecasting','Target food CPI YoY. Naive, seasonal-naive, SARIMA(1,0,0)(1,0,0,12), SARIMAX climate+controls. 76 common expanding-window origins at 1/3/6/12 months, prediction intervals, RMSE/MAE/MAPE and DM/BH comparisons.'),
 ('10 Lunar (supplementary)','Yasuda tide-year epoch and 18.613-year period; target tide-years 1/10/13 El Nino, 3/12/16 La Nina; 5,000 seeded phase-randomized surrogates; FDR; descriptive 2016-2026 holdout; PyEphem node/standstill cross-check. No lunar Granger test or ENSO forecast.'),
 ('11-13 Synthesis/dashboard/report','Register story and scorecard; seven-page read-only Streamlit/Plotly dashboard; audit sections, bibliography, result IDs, payloads and selected headline values; run ordered checks and tests.')]
 for h,d in steps: story += [Paragraph(h,s['H3X']),P(d)]
 story += [Paragraph('Feature definitions',s['H2X'])]
 feat=[['Feature','What it means'],['RONI / ONI','NOAA centered 3-month overlapping SST anomaly indices. Phase rules use +/-0.5 deg C and persistence where specified; seasonal global episode rules are a distinct configured classification.'],['Rainfall anomaly','Monthly/seasonal rainfall minus the region and calendar-month climatology over 1981-2010. Global regional grid means are cosine-latitude weighted.'],['SPI','Standardized Precipitation Index. Fit a two-parameter Gamma distribution to accumulated rainfall for scales 1/3/6/12 months, map CDF to standard normal. Negative = drier; project drought flag SPI-3 <= -1.'],['Price change','100*ln(Pt/Pt-1) for MoM; year-over-year compares t with t-12. World prices are nominal USD, not local retail prices.'],['Yield anomaly','Yield compared to a strictly trailing 5-year mean; shift(1) precedes rolling window to avoid using current/future yield.'],['BH q-value','Benjamini-Hochberg adjustment controls expected false-discovery proportion within a declared family; it does not cure dependence or make exploratory analyses confirmatory.'],['ADF / KPSS','ADF null: unit root. KPSS null: stationarity. Contradictory results are documented, not selectively resolved.'],['STL','Seasonal-Trend decomposition using Loess; descriptive trend/seasonal/remainder components.'],['Granger test','Does past X add predictive information for Y beyond past Y at specified lags? Predictive precedence, not structural causality.']]
 story += [tab(feat,[110,388])]
def add_key_results(story,registry):
 story += [Paragraph('Results reference: what the evidence says',s['H1X']),P('Quote the result ID for every claim. Full estimates, periods, sample sizes and table payloads are indexed in results/registry.json.')]
 e=registry['T-FCST-02']; df=pd.read_csv(ROOT/e['payload']); rows=[['Horizon','Model','n','MAE (pp)','RMSE (pp)','95% coverage']]; labels={'naive':'Naive','seasonal_naive':'Seasonal naive','sarima':'SARIMA','sarimax_climate_controls':'SARIMAX climate + controls'}
 for _,r in df.iterrows(): rows.append([f'{int(r.horizon)} mo',labels.get(r.model,r.model),int(r.n),f'{r.mae:.2f}',f'{r.rmse:.2f}',f'{r.coverage_95:.1%}'])
 story += [Paragraph('Forecast scores by horizon',s['H2X']),tab(rows,[47,194,36,70,74,77]),P('MAE/RMSE are inflation percentage-point errors. MAPE is unstable when actual YoY inflation is near zero or negative, and is not the main comparison. SARIMAX bundles climate and economic controls; climate-only forecast value is unidentified.','SmallX'),Paragraph('Key conclusions and caveats',s['H2X'])]
 findings=[
 ('Pakistan Rabi rainfall','+15.28 mm per RONI deg C; 95% CI +3.90 to +26.67; BH q=0.034; 90 region-season observations across 46 years. Region heterogeneity covariance rank 6/7. T-PAK-02/05.'),
 ('Kharif and early warning','National Kharif -10.37 mm/deg C, q=0.689; no one of 8 Kharif slopes or 8 warning risk differences survives BH. Episode windows overlap; small samples. T-PAK-02/08.'),
 ('Global rainfall','Argentina/Pampas summer q=0.014; Indonesia wet season q=0.017; Southern Africa summer q=0.017; 3/10 omnibus tests. Zero pairwise phase contrasts pass 20-test FDR. T-GLB-03/04.'),
 ('Crop/commodity outcomes','Zero of 18 Pakistan crop tests; 0/18 World crop yield tests; zero significant among 65 ENSO lag correlations and 65 oil-controlled regressions after BH. Limited power and aggregation. T-PAK-09, T-GLB-05/06.'),
 ('Food CPI lag associations','SPI-3 r=-0.267 at lag 10 (q=0.004); wheat r=+0.214 at lag 1 (q=0.049); rice r=-0.256 at lag 5 (q=0.004). Bivariate, not causal. T-LAG-03.'),
 ('Granger','Five adjacent links; no AIC-primary link survives 5-link BH. BIC sensitivity differs, showing lag-order sensitivity. T-GR-01.'),
 ('VAR/IRF','7-variable AIC VAR with 6 lags and n=129 is stable; residual whiteness p=3.69e-10 and normality p=1.02e-17 reject. RONI IRF 95% bootstrap bands include zero. Model-dependent, not causal. T-VAR-02, F-IRF-01/02.'),
 ('Lunar replication','1871-2015: 145 DJF winters, about 7.79 cycles. Six target bins vs others -0.014 deg C, surrogate p=q=0.907. Direction score +0.457 deg C, p=0.011 but q=0.088. Stahle proxy q=0.032 is not independent because Yasuda used it. T-LUN-03/04.')
 ]
 for h,d in findings: story += [Paragraph(h,s['H3X']),P(d)]
 story += [PageBreakIfNotEmpty()]
def add_viva(story):
 story += [Paragraph('Viva preparation: questions and model answers',s['H1X']),P('Use these as explanations, not memorized scripts. State result IDs and limitations. Do not convert a correlation, lag, Granger statistic, VAR response or event benchmark into a causal claim.'),Paragraph('One-minute answer',s['H2X']),P('We tested whether a proposed climate-to-food chain is visible in time-series data, prioritizing Pakistan and comparing global regions. We combined NOAA ENSO indices, DWD GPCC rainfall, FAOSTAT crops, World Bank commodity/inflation series, PBS food CPI and SBP macro data. The clearest Pakistan result is preceding ENSO associated with Rabi rainfall. Later crop, commodity, CPI-policy and forecast links are weaker or null. Climate-plus-controls did not beat SARIMA. The lunar test is supplementary and its primary composite is null. We conclude there are selected associations, not a causal domino chain.')]
 qa=[
 ('1. What practical problem does the project address?','It tests each link in the popular climate-to-food-inflation story and separates climate signals from global prices, exchange rates and oil as far as the available data allow. It also tests forecast improvement rather than relying only on correlations.'),
 ('2. What is the main conclusion?','There is no evidence for a continuous Moon-to-Pakistan-inflation chain. Some seasonal/regional rainfall associations are measured, but crop and global commodity tests are null after correction, the primary lunar contrast is null, and climate-plus-controls does not beat univariate SARIMA.'),
 ('3. Which result is strongest?','Preceding-season RONI and Pakistan Rabi rainfall: +15.28 mm per RONI degree C, 95% CI +3.90 to +26.67, BH q=0.034. This is an association across 90 seasonal-region observations in 46 years, not proof ENSO caused rainfall.'),
 ('4. Why avoid causal language?','Observational series may have confounders, feedback, common trends, measurement issues and overlapping events. Lag correlation shows alignment; Granger tests predictive precedence under a model. Neither alone identifies intervention effects.'),
 ('5. What is RONI? Why use it?','NOAA CPC Relative Oceanic Nino Index is a centered three-month overlapping SST anomaly relative to tropical conditions. It is the proposal’s main ENSO measure. ONI and Nino 3.4 were retained for comparison. Prepared monthly RONI/ONI end 2026-09; 2026-10 is missing due to NOAA latency.'),
 ('6. How are ENSO phases classified?','A configured +/-0.5 deg C threshold plus persistence of five overlapping seasons is used where official-style monthly event rules apply. Other seasonal analyses use preceding-six-month RONI and group consecutive phase seasons into episodes. Explain that these are distinct analysis rules, not all the same official event label.'),
 ('7. Why GPCC instead of CHIRPS?','CHIRPS v3 timed out before complete retrieval: 184 of 550 intended Pakistan month windows were preserved, but not used as the complete primary series. GPCC v2025 gave complete global monthly land coverage through 2026-08 and checksum sidecars. Its 0.5-degree grid is coarser than CHIRPS 0.05 degree.'),
 ('8. Explain SPI-3.','It standardizes the probability of three-month accumulated precipitation against the historical reference distribution. The pipeline uses a two-parameter Gamma fit over 1981-2010 and converts cumulative probability to a normal score. SPI-3 <= -1 indicates a precipitation drought month; it does not directly measure soil moisture or crop loss.'),
 ('9. Why separate annual crops and monthly climate/prices?','FAOSTAT crop production/yield is annual. Upsampling it would repeat values and fabricate monthly sample size. Separate monthly and annual tables preserve observed frequencies.'),
 ('10. How did you handle missing data and CPI source changes?','No silent interpolation. Source-latency, structural start dates and SPI burn-in remain missing and are documented. World Bank food CPI runs through 2025-03; PBS official monthly review extends from 2025-04 to 2026-10 with an explicit provenance tag. Overlap and base-year consistency are checked.'),
 ('11. What do the seven PBS gaps mean?','Official item annexures for 2022-07 to 2022-12 and 2024-02 are missing/incorrectly linked. No substitute or neighboring month was used. Aggregate food CPI can support core analyses, but item-level perishable-versus-staple pass-through cannot be tested.'),
 ('12. How did you prevent forecast leakage?','Expanding-window time-ordered origins train only on past data. Predictors/transforms are backward-looking; future exogenous inputs are held at their latest available one-month-lagged values. Crop yield baseline is prior-five-year mean using shift(1). Real-time availability limitations are still noted.'),
 ('13. What is prewhitening?','Filter predictor serial dependence, apply the same filter to the outcome, then examine residual cross-correlation. This reduces spurious alignment from persistence, but depends on model specification and is not causal identification.'),
 ('14. What does Granger testing say?','Does X history add predictive information for Y beyond Y own history, at chosen lags? AIC is primary, BIC sensitivity. No AIC link survives the five-link BH family. This is predictive precedence, not structural causality; lag selection sensitivity matters.'),
 ('15. Why adjust p-values?','There are many lags, regions, seasons and phase contrasts. BH correction controls expected false-discovery proportion within a declared test family. It does not fix dependence, low power or exploratory selection. The project reports counts and nulls.'),
 ('16. Why ADF and KPSS?','ADF null is unit root; KPSS null is stationarity. Their opposite nulls complement each other. Conflicts can reflect breaks, trend choices or low power and are logged rather than cherry-picked.'),
 ('17. What are the VAR results and limits?','The primary seven-variable AIC VAR uses six lags and is stable, but residual whiteness and normality reject strongly. RONI-shock bootstrap IRF bands include zero. Thus the dynamic summaries are conditional on a weakly diagnosed model and do not establish causal effects.'),
 ('18. Why include exchange rate, oil and world prices?','These are plausible competing pathways into domestic inflation. The controls reduce the risk of over-crediting climate. But SARIMAX includes climate and controls together, so climate-only forecast contribution is not identified.'),
 ('19. What is the forecast conclusion?','With 76 common origins, climate-plus-controls SARIMAX beats seasonal-naive at 1/3/6 months but not 12. It does not significantly beat univariate SARIMA at any horizon. Incremental climate value over SARIMA is not demonstrated.'),
 ('20. Why is MAPE huge?','Inflation can be near zero or negative, so dividing by the absolute actual makes MAPE unstable. MAE/RMSE in percentage points are more interpretable; prediction interval coverage also matters.'),
 ('21. What did the lunar test actually test?','It compares DJF Nino 3.4 in Yasuda target tide-years {1,10,13} El Nino and {3,12,16} La Nina with other years. The primary six-bin difference is -0.014 deg C, p=q=0.907. Directional p=0.011 fails eight-test BH q=0.088.'),
 ('22. Why is the Stahle proxy not independent validation?','Yasuda also used the Stahle tree-ring SOI reconstruction. Its sensitivity result reuses the same proxy; an independent long ENSO record is needed for independent confirmation.'),
 ('23. How should we discuss 2022 floods and inflation?','August 2022 had extreme rainfall and the next period had severe food inflation, but exchange-rate depreciation, commodity/energy and policy shocks co-occurred. The seasonal-naive comparison is descriptive, not a causal counterfactual.'),
 ('24. What is the weakest chain link?','Crop outcomes and ENSO early warnings are low-powered/null; global ENSO commodity tests are null; item-level price timing is unavailable; CPI-to-policy evidence is inconclusive; VAR residual tests fail; incremental forecast value over SARIMA is not shown. Cross-frequency effects cannot be ranked on one common scale.'),
 ('25. What would you improve next?','Complete official city/item price histories, sub-national crop-area weighted exposure, independent long paleoclimate proxies, climate-only ablation against controls-only models, better real-time exogenous data, and longer policy-rate history for break analysis.'),
 ('26. How can it be reproduced?','From repository root on Windows: .venv\\Scripts\\python.exe run_all.py; then pytest; launch Streamlit. Check MANIFEST, registry, STATUS and verification log. Cached unchanged stages skip; the last final audit used hash-valid caches and did not force an empty raw-data rebuild.')]
 for q,a in qa: story += [Paragraph(plain(q),s['QuestionX']),P(a,'AnswerX')]
 story += [Paragraph('Good follow-up questions for the panel',s['H2X']),P('Which next dataset would add the most value: official item prices, crop-area exposure, or an independent ENSO proxy? Which control-only forecast benchmark should be required before claiming climate adds predictive value?')]
def add_coverage(story):
 story += [Paragraph('Appendix A - actual processed-series coverage',s['H1X']),P('First/last dates and non-missing counts below are computed from the current processed Parquet files. Columns with incomplete source coverage do not share the full master-table period. Definitions and units are in docs/DATA_DICTIONARY.md.')]
 for fn,datecol in [('monthly_master.parquet','date'),('annual_master.parquet','year')]:
  df=pd.read_parquet(ROOT/'data'/'processed'/fn); rows=[['Column','First valid','Last valid','Observed / rows','Missing %']]
  for col in df.columns:
   if col==datecol:continue
   mask=df[col].notna(); count=int(mask.sum())
   if count:
    dates=df.loc[mask,datecol]; first=str(dates.min())[:10]; last=str(dates.max())[:10]
   else:first=last='none'
   rows.append([col,first,last,f'{count}/{len(df)}',f'{(1-count/len(df))*100:.1f}%'])
  story += [Paragraph(fn,s['H2X']),tab(rows,[158,93,93,87,68]),Spacer(1,8)]
 d=pd.read_parquet(ROOT/'data'/'processed'/'pakistan_rainfall_spi_monthly.parquet'); rows=[['Region','Start','End','Rows','Content']]
 for region,g in d.groupby('region',sort=False): rows.append([region,str(g.date.min())[:10],str(g.date.max())[:10],len(g),'rain, infill, gauges, anomalies, SPI-1/3/6/12'])
 story += [Paragraph('pakistan_rainfall_spi_monthly.parquet by region',s['H2X']),tab(rows,[108,93,93,48,249]),P('Panel range: monthly master Jan 1981-Oct 2026; RONI/ONI through Sep 2026, rainfall through Aug 2026, food CPI YoY through Oct 2026. Annual crop panel through 2024. Long Nino 3.4 valid through Sep 2026. Exact column-by-column endpoints above are read from current output files.','SmallX'),PageBreakIfNotEmpty()]
def add_registry_appendix(story,registry):
 story += [Paragraph('Appendix B - results registry index',s['H1X']),P('The results registry maps every report/dashboard claim to a stable ID and payload. Current registry: 78 artifacts (53 tables, 22 figures, 3 scalar/story entries). Payload paths are repository-relative; registry parameters include methods, sources, sample periods and figure takeaways.')]
 rows=[['ID','Kind','Stage','Payload','n / period']]
 for rid,e in sorted(registry.items()):
  per=e.get('period',{}); desc=f"n={e.get('n')}" if e.get('n') is not None else ''
  if per: desc += ('; ' if desc else '')+f"{per.get('start','?')} to {per.get('end','?')}"
  rows.append([rid,e.get('kind',''),e.get('stage',''),e.get('payload',''),desc])
 story += [tab(rows,[55,43,100,205,187]),P('Use report/story.md for the narrative, report/report.md for the formal report, and data/MANIFEST.md for the complete raw-source audit. The dashboard reads registry and processed data only.','SmallX'),PageBreakIfNotEmpty()]
def add_glossary_refs(story):
 story += [Paragraph('Appendix C - glossary',s['H1X'])]
 terms=[('ADF','Augmented Dickey-Fuller; null hypothesis is a unit root.'),('BH-FDR','Benjamini-Hochberg false-discovery-rate correction within a declared family.'),('CPI','Consumer Price Index; forecast target is Pakistan food CPI YoY.'),('DJF','December-January-February winter season.'),('ENSO','El Nino-Southern Oscillation, measured here with RONI and comparator indices.'),('FEVD','Forecast Error Variance Decomposition; model-conditional forecast-error shares.'),('GPCC','Global Precipitation Climatology Centre monthly precipitation analysis.'),('HAC','Heteroskedasticity- and autocorrelation-consistent covariance estimator.'),('IRF','Impulse Response Function; model-based response under a specified VAR/identification.'),('Kharif / Rabi','Configured Pakistan rainfall seasons June-September and December-March.'),('KPSS','Stationarity test; null is level/trend stationarity.'),('RONI','Relative Oceanic Nino Index, NOAA CPC centered 3-month anomaly.'),('SARIMA/X','Seasonal ARIMA; SARIMAX adds exogenous inputs.'),('SPI','Standardized Precipitation Index at multi-month precipitation scale.'),('STL','Seasonal-Trend decomposition using Loess.'),('VAR','Vector autoregression over lagged values of the included variables.'),('YoY / MoM','Year-over-year / month-over-month change.')]
 story += [tab([['Term','Meaning']]+[[a,b] for a,b in terms],[110,388]),Paragraph('Appendix D - pinned software versions' ,s['H1X']),P('Versions are read directly from requirements.txt in this repository snapshot. Python runtime requirement is 3.11 or newer; the actual project environment used Python 3.13. Package pins below are the declared reproducibility environment.'),tab([['Package','Pinned version']]+[[line.split('==',1)[0],line.split('==',1)[1]] for line in (ROOT/'requirements.txt').read_text(encoding='utf-8').splitlines() if '==' in line and not line.lstrip().startswith('#')],[250,248]),Paragraph('Appendix E - selected verified literature',s['H1X']),P('The literature search is targeted, not exhaustive. Entries were marked verified in LITERATURE.md after authoritative article/abstract/dataset records were checked. Only verified sources are included in report/references.bib.')]
 refs=[
 'Adnan et al. (2016). Influence of Natural Forcing Phenomena on Precipitation of Pakistan. Pakistan Journal of Meteorology, 12(24).',
 'Kazmi et al. (2023). ENSO’s Role in Improving an Interannual Model for Summer Rainfall over Pakistan. Pakistan Journal of Meteorology, 15(29).',
 'Virk and Ullah (2026). The Role of Atmospheric Patterns and ENSO Phases on Extreme Precipitation Associated With Floods in the Eastern Rivers Basin of Pakistan. Earth and Space Science, 13, e2025EA004750. DOI 10.1029/2025EA004750.',
 'State Bank of Pakistan (2026). Climate Change and its Impact on Pakistan’s Economy. Annual Report FY26, chapter 6.',
 'State Bank of Pakistan (2016). Exchange Rate Pass-Through to Domestic Prices: A Case Study of Pakistan. Working Paper 76.',
 'Curtis and Adler (2008). The El Nino-Southern Oscillation and Global Precipitation. Geography Compass, 2(6), 2019-2040. DOI 10.1111/j.1749-8198.2008.00105.x.',
 'Iizumi et al. (2014). Impacts of El Nino Southern Oscillation on the global yields of major crops. Nature Communications, 5, 3712. DOI 10.1038/ncomms4712.',
 'Ubilava (2017). The ENSO Effect and Asymmetries in Wheat Price Dynamics. World Development, 96, 490-502. DOI 10.1016/j.worlddev.2017.03.031.',
 'Kotz et al. (2024). Global warming and heat extremes to enhance inflationary pressures. Communications Earth & Environment, 5, 116. DOI 10.1038/s43247-023-01173-x.',
 'WMO and Global Water Partnership (2016). Handbook of Drought Indicators and Indices.',
 'Bergmeir, Hyndman and Koo (2018). A note on the validity of cross-validation for evaluating autoregressive time series prediction. Computational Statistics & Data Analysis, 120, 70-83. DOI 10.1016/j.csda.2017.11.003.',
 'Yasuda (2018). Impact of the astronomical lunar 18.6-yr tidal cycle on El-Nino and Southern Oscillation. Scientific Reports, 8, 15206. DOI 10.1038/s41598-018-33526-4.',
 'Ray (2007). Decadal Climate Variability: Is There a Tidal Connection? Journal of Climate, 20(14), 3542-3560. DOI 10.1175/JCLI4193.1.',
 'Joshi et al. (2023). The modelled climatic response to the 18.6-year lunar nodal cycle and its role in decadal temperature trends. Earth System Dynamics, 14, 443-455. DOI 10.5194/esd-14-443-2023.',
 'Stahle et al. (1998). Experimental dendroclimatic reconstruction of the Southern Oscillation. Bulletin of the American Meteorological Society, 79, 2137-2152. DOI 10.1175/1520-0477(1998)079<2137:EDROTS>2.0.CO;2.',
 'NOAA NCEI. Stahle et al. 1998 Southern Oscillation Index reconstruction. Dataset DOI 10.25921/4m9h-fv47.']
 for ref in refs: story.append(P(ref,'SmallX'))
 story += [Paragraph('Reproducibility and project navigation',s['H1X']),P('Pinned packages are in requirements.txt and pyproject.toml; random seed is 473 (proxy sensitivity 474). run_all.py executes ordered stages s00-s12 and halts when a check fails; cached outputs are skipped when input hashes match. `--force` reruns stages and should be used with care around immutable raw-data acquisition.'),P('Windows commands from repository root: `.venv\\Scripts\\python.exe run_all.py`; `.venv\\Scripts\\python.exe -m pytest -q -p no:cacheprovider`; `.venv\\Scripts\\python.exe -m streamlit run dashboard/app.py`; `.venv\\Scripts\\python.exe scripts\\build_project_viva_report.py`. The dashboard pages are Overview, Data Explorer, Lunar Cycle, Shock Simulator, Forecasts, Findings and Global Patterns.'),P('Core files: README.md setup; STATUS.md gates; DECISIONS.md deviations; DATA_BLOCKERS.md missing records; HYPOTHESES.md preregistration; LITERATURE.md verified research; data/MANIFEST.md raw hashes and provenance; docs/DATA_DICTIONARY.md processed schema; results/registry.json stable IDs; logs/verification_log.md test record.'),P('Final audit note: the ordered audit used existing hash-valid cached outputs. A from-empty-artifact rebuild was not run because ingest could redownload or write immutable raw sources. The PDF is a point-in-time report and should be regenerated after changing inputs/results.','SmallX')]
def build():
 registry=json.loads(REG.read_text(encoding='utf-8'))['results']; story=[PageBreak()]
 add_toc(story); add_brief(story); add_project_map(story); add_sources(story); add_workflow(story)
 story += [Paragraph('Formal report: findings by research question',s['H1X']),P('The following section carries forward the formal final report, including its results, limitations, registered figure IDs, case studies and statistical interpretations.')]
 add_md_report(story,registry); add_key_results(story,registry); add_viva(story); add_coverage(story); add_registry_appendix(story,registry); add_glossary_refs(story)
 OUT.parent.mkdir(parents=True,exist_ok=True); VivaDoc(str(OUT)).build(story)
 print(f'Created {OUT}')
 print(f"Registry entries: {len(registry)}; figures: {sum(v.get('kind')=='figure' for v in registry.values())}")
if __name__=='__main__': build()
