import json
S='/mnt/project-files/chicagoland/maps/appeal_finder/site/ap/deadlines.json'
cook_codes={'Barrington':10,'Berwyn':11,'Bloom':12,'Bremen':13,'Calumet':14,'Cicero':15,'Elk Grove':16,'Evanston':17,'Hanover':18,'Lemont':19,'Leyden':20,'Lyons':21,'Maine':22,'New Trier':23,'Niles':24,'Northfield':25,'Norwood Park':26,'Oak Park':27,'Orland':28,'Palatine':29,'Palos':30,'Proviso':31,'Rich':32,'River Forest':33,'Riverside':34,'Schaumburg':35,'Stickney':36,'Thornton':37,'Wheeling':38,'Worth':39,'Hyde Park':70,'Jefferson':71,'Lake':72,'Lake View':73,'North Chicago':74,'Rogers Park':75,'South Chicago':76,'West Chicago':77}
# 2026 Assessor calendar (checked 2026-12-11): name: (notice, last file, BOR open, BOR close)
A={'Bloom':('2026-11-03','2026-12-17',None,None),'Orland':('2026-09-24','2026-11-06',None,None),'River Forest':('2026-04-20','2026-06-02','2026-08-03','2026-09-01'),
'Riverside':('2026-04-24','2026-06-08','2026-08-03','2026-09-01'),'Oak Park':('2026-05-06','2026-06-18','2026-08-03','2026-09-01'),'Berwyn':('2026-05-20','2026-07-06','2026-08-31','2026-09-29'),
'Cicero':('2026-06-17','2026-07-31','2026-08-31','2026-09-29'),'Palos':('2026-06-03','2026-07-17','2026-08-31','2026-09-29'),'Stickney':('2026-06-29','2026-08-12','2026-10-08','2026-11-06'),
'Lyons':('2026-07-23','2026-09-03','2026-10-08','2026-11-06'),'Bremen':('2026-08-12','2026-09-24','2026-11-09','2026-12-08'),'Lemont':('2026-08-17','2026-09-29','2026-11-09','2026-12-08'),
'Calumet':('2026-08-20','2026-10-02','2026-11-09','2026-12-08'),'Worth':('2026-09-01','2026-10-15','2026-12-01','2026-12-30'),'Proviso':('2026-09-14','2026-10-27','2026-12-01','2026-12-30'),
'Thornton':('2026-10-08','2026-11-23',None,None),'Rich':('2026-10-21','2026-12-04',None,None),'South Chicago':('2026-10-30','2026-12-15',None,None),'Jefferson':('2026-09-29','2026-11-12',None,None),
'Norwood Park':('2026-04-13','2026-05-26','2026-08-03','2026-09-01'),'Rogers Park':('2026-04-17','2026-06-01','2026-08-03','2026-09-01'),'Evanston':('2026-04-22','2026-06-04','2026-08-03','2026-09-01'),
'New Trier':('2026-05-07','2026-06-22','2026-08-03','2026-09-01'),'Lake View':('2026-05-28','2026-07-13','2026-08-31','2026-09-29'),'Maine':('2026-06-05','2026-07-21','2026-08-31','2026-09-29'),
'Elk Grove':('2026-06-22','2026-08-04','2026-08-31','2026-09-29'),'West Chicago':('2026-07-10','2026-08-21','2026-10-08','2026-11-06'),'Northfield':('2026-07-24','2026-09-04','2026-10-08','2026-11-06'),
'Barrington':('2026-08-11','2026-09-23','2026-11-09','2026-12-08'),'Hyde Park':('2026-08-26','2026-10-08','2026-11-09','2026-12-08'),'Leyden':('2026-08-31','2026-10-14','2026-12-01','2026-12-30'),
'Wheeling':('2026-09-09','2026-10-22','2026-12-01','2026-12-30'),'Lake':('2026-09-16','2026-10-29','2026-12-01','2026-12-30'),'Palatine':('2026-09-22','2026-11-04',None,None),
'North Chicago':('2026-10-09','2026-11-24',None,None),'Schaumburg':('2026-10-06','2026-11-19',None,None),'Hanover':('2026-10-22','2026-12-07',None,None),'Niles':('2026-10-20','2026-12-03',None,None)}
cook={str(cook_codes[k]):{'name':k,'ccao':[a,b],'bor':[c,d] if c else None} for k,(a,b,c,d) in A.items()}
lake_rows="""Antioch 9/17 10/19|Avon 8/27 9/28|Benton 7/23 8/24|Cuba 8/20 9/21|Ela 7/23 8/24|Fremont 8/27 9/28|Grant 8/13 9/14|Lake Villa 9/3 10/5|Libertyville 8/20 9/21|Moraine 9/3 10/5|Newport 9/3 10/5|Shields 10/1 11/2|Vernon 9/24 10/26|Warren 8/6 9/8|Wauconda 8/13 9/14|Waukegan 8/6 9/8|West Deerfield 8/13 9/14|Zion 8/13 9/14"""
LT={"1": "Antioch", "10": "Moraine", "11": "Newport", "12": "Shields", "13": "Vernon", "14": "Warren", "15": "Wauconda", "16": "Waukegan", "17": "West Deerfield", "18": "Zion", "2": "Avon", "3": "Benton", "4": "Cuba", "5": "Ela", "6": "Fremont", "7": "Grant", "8": "Lake Villa", "9": "Libertyville"}
inv={v:k for k,v in LT.items()}
def d(md): m,dd=md.split('/');return f'2026-{int(m):02d}-{int(dd):02d}'
lake={}
for r in lake_rows.split('|'):
    p=r.split();name=' '.join(p[:-2]);lake[inv[name]]={'name':name,'pub':d(p[-2]),'bor':[None,d(p[-1])]}
dup_rows=[('01','Wayne','2026-08-28','2026-09-28'),('02','Bloomingdale','2026-09-25','2026-10-26'),('03','Addison','2026-09-11','2026-10-13'),('04','Winfield','2026-10-23','2026-11-23'),('05','Milton','2026-10-09','2026-11-09'),('06','York','2026-09-04','2026-10-05'),('07','Naperville','2026-09-11','2026-10-13'),('08','Lisle','2026-10-09','2026-11-09'),('09','Downers Grove','2026-10-02','2026-11-02'),('10','Downers Grove','2026-10-02','2026-11-02')]
dup={k:{'name':n,'pub':p,'bor':[None,c]} for k,n,p,c in dup_rows}
out={'checked':'2026-12-11','season':2026,'next':2027,
 'note2027':'2027 dates are not published yet. Cook reassesses the City of Chicago in 2027; Lake, DuPage and Will counties reassess every property (general assessment year).',
 'cook':cook,'lake':lake,'dup':dup,
 'will':{'all':{'name':'Will County','pub':'2026-08-12','bor':[None,'2026-09-14']}},  # one countywide window (willcountysoa.com/AssessmentComplaintProcess)
 'src':{'ccao':'https://www.cookcountyassessoril.gov/assessment-calendar-and-deadlines','bor':'https://appeals.cookcountyboardofreview.com/','lake':'https://www.lakecountyil.gov/4219/Assessment-Notices','dup':'https://www.dupagecounty.gov/government/departments/supervisor_of_assessments/assessment_status.php','will':'https://willcountysoa.com/AssessmentComplaintProcess','ptab':'https://ptab.illinois.gov/filing.html'}}
import os;os.makedirs(os.path.dirname(S),exist_ok=True)
json.dump(out,open(S,'w'),indent=0)
print(len(cook),len(lake),len(dup))
