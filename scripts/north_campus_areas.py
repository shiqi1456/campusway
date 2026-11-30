"""North Campus scope and schematic placements.

Each area lists (building ID, display name, schematic x, schematic y,
modeled upper levels). Zero upper levels means public approach only.
Places outside the original core use approximate diagram positions.
"""

CAMPUS_MAP = 'https://www.buffalo.edu/administrative-services/managing-facilities/planning-designing-and-construction/campus-maps.html'
PROFILES = 'https://www.buffalo.edu/administrative-services/managing-facilities/planning-designing-and-construction/building-profiles.html'
ELLICOTT = 'https://www.buffalo.edu/campusliving/find-your-home/where-can-i-live/residence-halls/ellicott-complex.html'
GOVERNORS = 'https://www.buffalo.edu/campusliving/find-your-home/conference-event-housing.html'
HOUSING = 'https://www.buffalo.edu/campusliving/find-your-home/where-can-i-live/apartments.html'
CAPEN_DIRECTIONS = 'https://www.buffalo.edu/career/about/directions.html'

# The anchor is an existing outdoor junction. Each area's new buildings reach
# it through an explicit outdoor hub; proximity never creates an indoor link.
AREAS = [
    ('science','Natural Science','p-west', 400,500, ('talbert','nsc'), (
        ('math','Mathematics Building',580,160,2), ('computing','Computing Center',750,170,2),
        ('fronczak','Fronczak Hall',710,300,3))),
    ('capen-core','Capen and One World Café','p-capen',1180,250, ('capen','norton','knox','bonner'), (
        ('ketter','Ketter Hall',1060,110,2),)),
    ('engineering','Engineering','p-east',1910,60, ('bell','furnas','jarvis'), (
        ('davis','Davis Hall',1390,-130,3),)),
    ('union-commons','Student Union and UB Commons','p-east',2110,370, ('student_union',), (
        ('ub-commons','UB Commons',2175,240,1), ('bookstore','University Bookstore',2360,285,0))),
    ('park','Park and Management','p-lockwood',1710,750, ('obrian','baldy','lockwood'), (
        ('park','Park Hall',1300,760,3), ('alfiero','Alfiero Center',1450,850,2),
        ('jacobs-management','Jacobs Management Center',1610,895,2))),
    ('clemens','Clemens and Arts','p-east',2240,620, (), (
        ('clemens','Clemens Hall',2120,540,4), ('baird','Baird Hall',2260,700,2),
        ('slee','Slee Hall',2420,760,1), ('cfa','Center for the Arts',2460,560,2))),
    ('alumni','Alumni and Athletics','p-lockwood',2570,915, (), (
        ('alumni-arena','Alumni Arena',2680,730,2), ('murchie','Murchie Family Fieldhouse',2880,880,0),
        ('stadium','UB Stadium',3080,1030,0), ('morris','Morris Sports Performance Center',2850,1080,0),
        ('bissell','Bissell Hall',2700,1130,0))),
    ('hochster','Cooke and Hochstetter','p-obrian',1090,790, (), (
        ('cooke','Cooke Hall',940,860,3), ('hochstetter','Hochstetter Hall',1110,1000,3),
        ('greenhouse','Laboratory Greenhouse',850,1010,0))),
    ('beane','Beane and Campus Services','p-talbert',280,1030, (), (
        ('crofts','Crofts Hall',180,1120,0), ('beane','Beane Service Center',370,1200,0),
        ('statler','Statler',180,1310,0), ('sustainability','Sustainability Center',510,1140,0),
        ('baker','Baker Chilled Water Plant',530,1320,0), ('grow','GRoW Home',340,1390,0))),
    ('ellicott','Ellicott Complex','p-east',2090,-655, (), (
        ('academic-center','Academic Center',1910,-690,1), ('evans','Evans Quad',1760,-800,0),
        ('fargo','Fargo Quad',1910,-880,0), ('red-jacket','Red Jacket Quad',2100,-900,0),
        ('richmond','Richmond Quad',2280,-870,0), ('spaulding','Spaulding Quad',2370,-710,0),
        ('wilkeson','Wilkeson Quad',2240,-660,0))),
    ('governors','Governors Complex','p-west',395,-290, (), (
        ('lehman','Lehman Hall',230,-250,0), ('dewey','Dewey Hall',230,-420,0),
        ('roosevelt','Roosevelt Hall',420,-440,0), ('clinton','Clinton Hall',555,-310,0))),
    ('greiner','Greiner Hall','p-east',2010,-410, (), (
        ('greiner','Greiner Hall',1945,-560,0),)),
    ('villages','Campus Apartment Villages','p-talbert',230,720, (), (
        ('hadley','Hadley Village',150,545,0), ('flint','Flint Village',445,810,0),
        ('south-lake','South Lake Village',2530,-210,0), ('creekside','Creekside Village',2250,-1080,0))),
]
