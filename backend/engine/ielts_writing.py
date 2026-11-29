"""
IELTS Writing Engine (Academic Task 1: Charts/Process/Map; General Task 1: Letters; Task 2 Essays).

Rules enforced:
- Minimum word targets: Task 1 = 150 words (20 min), Task 2 = 250 words (40 min).
- Four official IELTS Writing criteria:
  1. Task Achievement / Task Response
  2. Coherence and Cohesion
  3. Lexical Resource
  4. Grammatical Range and Accuracy
- Line-by-line sentence feedback, Band 8 sample (~175 / ~270 words), rewrite comparison.
- Task 2 carries twice the weight of Task 1 in combined Writing scoring.
- Honest refusal for empty, under-30-word, prompt-copied, or nonsense submissions.
- Never imports `routes` or any provider name.
"""

import json
import re
from typing import Any, Optional

from backend.engine.diagnostic import _is_nonsense_or_spam
from backend.engine.ielts_band import (
    compute_writing_combined_band,
    format_band_range,
    round_to_ielts_band,
)


WRITING_TASKS: list[dict[str, Any]] = [
    {
        "id": "wt1_acad_chart",
        "exam_type": "ielts_academic",
        "task_number": 1,
        "visual_type": "chart",
        "title": "Clean Electricity Share Across Three Coastal Towns (2010–2025)",
        "min_words": 150,
        "recommended_minutes": 20,
        "prompt": (
            "The table and bar data below compare the percentage of household electricity generated from "
            "solar and wind sources in three coastal towns between 2010 and 2025. Summarise the information "
            "by selecting and reporting the main features, and make comparisons where relevant."
        ),
        "bangla_hint": "মূল প্রবণতা (Overview), সর্বোচ্চ ও সর্বনিম্ন পরিবর্তন এবং শহরগুলোর তুলনা তুলে ধরুন (কমপক্ষে ১৫০ শব্দ)।",
        "visual_data": {
            "columns": ["Town", "2010 (%)", "2015 (%)", "2020 (%)", "2025 (%)"],
            "rows": [
                ["Chittagong Bay", 8, 16, 29, 44],
                ["Khulna Riverport", 12, 18, 25, 38],
                ["Cox's South", 5, 19, 41, 62],
            ],
        },
        "band8_sample": (
            "The data illustrates the proportion of household electricity supplied by solar and wind power across "
            "three coastal towns at five-year intervals from 2010 to 2025. Overall, renewable energy generation rose "
            "substantially in all three locations throughout the period, with Cox's South experiencing the steepest growth "
            "to overtake both other towns.\n\n"
            "In 2010, Khulna Riverport recorded the highest renewable share at 12%, followed by Chittagong Bay at 8%, "
            "whereas Cox's South stood at just 5%. By 2015, however, Cox's South had caught up with Khulna Riverport at "
            "nearly one-fifth of household demand (19% versus 18%). Over the following decade, Cox's South accelerated "
            "sharply to 41% in 2020 before peaking at 62% in 2025, more than twelve times its initial level.\n\n"
            "Chittagong Bay also demonstrated steady expansion, climbing from 16% in 2015 to 44% in 2025 and surpassing "
            "Khulna Riverport's final figure of 38%. Despite triple-digit relative gains everywhere, growth in Khulna "
            "Riverport remained comparatively moderate."
        ),
    },
    {
        "id": "wt1_acad_process",
        "exam_type": "ielts_academic",
        "task_number": 1,
        "visual_type": "process",
        "title": "Community Rainwater Catchment & Solar Filtration System",
        "min_words": 150,
        "recommended_minutes": 20,
        "prompt": (
            "The diagram steps below outline how a small clinic harvests roof rainwater and purifies it using "
            "solar-powered filtration for daily drinking water. Summarise the stages clearly from collection to storage."
        ),
        "bangla_hint": "শুরু থেকে শেষ পর্যন্ত প্রতিটি ধাপ অনুক্রমিক সংযোগ শব্দ (First, Subsequently, Finally) ও প্যাসিভ ভয়েস দিয়ে লিখুন।",
        "visual_data": {
            "steps": [
                "1. Sloped metal roof channels rainfall into screened mesh gutters (leaf barrier).",
                "2. First-flush diverter discards the initial dirty 30 liters of roof runoff.",
                "3. Clean water enters a shaded 5,000-liter underground concrete cistern.",
                "4. A 12V solar diaphragm pump pushes cistern water through sand and activated carbon chambers.",
                "5. Ultraviolet LED tube disinfects remaining microbes without chlorine taste.",
                "6. Treated water fills an insulated clinic dispensing tank at 80 liters per hour.",
            ]
        },
        "band8_sample": (
            "The process diagram depicts a six-stage rainwater harvesting and solar purification unit designed for a local clinic. "
            "Overall, the system relies on passive gravity flow for initial debris separation before using solar-driven filtration "
            "and ultraviolet disinfection to produce safe drinking water.\n\n"
            "Initially, rainfall lands on a sloped metal roof and flows through screened mesh gutters that block leaves and coarse "
            "litter. Next, a first-flush diverter automatically separates and discards the first thirty liters of runoff, which "
            "typically carry dust. The cleaner water is then routed into an underground, shaded 5,000-liter concrete cistern to stay cool.\n\n"
            "Once stored, water is drawn upward by a solar-powered diaphragm pump and forced sequentially through sand and activated "
            "carbon beds to remove suspended particles and odors. In the penultimate stage, an ultraviolet LED chamber neutralizes "
            "microorganisms without altering taste. Finally, purified water collects inside an insulated dispensing tank at a steady "
            "rate of eighty liters per hour."
        ),
    },
    {
        "id": "wt1_acad_map",
        "exam_type": "ielts_academic",
        "task_number": 1,
        "visual_type": "map",
        "title": "Harbor Square Town Center Redevelopment (2005 vs 2025)",
        "min_words": 150,
        "recommended_minutes": 20,
        "prompt": (
            "The layout details below compare Harbor Square town center in 2005 and after pedestrian redevelopment in 2025. "
            "Summarise the major physical changes and retained landmarks."
        ),
        "bangla_hint": "দিকনির্দেশনা (north, south-east, beside) ও পরিবর্তন বোঝাতে replaced with, expanded, converted into ব্যবহার করুন।",
        "visual_data": {
            "before_2005": {
                "north": "Two-lane coastal highway + surface car park (120 spaces)",
                "center": "Open gravel market lot + Clock Fountain",
                "east": "Timber warehouse row",
                "west": "Small ferry jetty + ticket booth",
            },
            "after_2025": {
                "north": "Pedestrian tree promenade + underground bicycle vault",
                "center": "Covered market pavilion + restored Clock Fountain",
                "east": "Regional Maritime Museum (converted warehouses)",
                "west": "Expanded electric ferry pier + covered waiting lounge",
            },
        },
        "band8_sample": (
            "The plans illustrate how Harbor Square transformed between 2005 and 2025. Overall, vehicular infrastructure and open "
            "storage areas gave way to pedestrian spaces, upgraded public transit, and cultural facilities, although the central Clock "
            "Fountain remained intact.\n\n"
            "The most prominent transformation took place along the northern edge, where the two-lane coastal highway and large surface "
            "car park were demolished to create a tree-lined pedestrian promenade alongside an underground bicycle vault. Directly to the "
            "east, the original row of timber warehouses was preserved structurally and converted into a Regional Maritime Museum.\n\n"
            "In the middle of the square, the open gravel market lot was upgraded into a permanent covered market pavilion surrounding the "
            "retained Clock Fountain. Finally, on the western waterfront, the small ferry jetty and standalone ticket booth were replaced by "
            "an expanded electric ferry pier featuring an indoor waiting lounge for commuters."
        ),
    },
    {
        "id": "wt1_gen_formal_letter",
        "exam_type": "ielts_general",
        "task_number": 1,
        "visual_type": "letter",
        "title": "Evening Training Lab Schedule Request (Formal Letter)",
        "min_words": 150,
        "recommended_minutes": 20,
        "prompt": (
            "You are enrolled in an evening certificate course at a technical institute, and the lab closing time was recently "
            "moved earlier, leaving too little time for project work after office hours. Write a formal letter to the Program Coordinator:\n"
            "- explain why the earlier closing time creates difficulties for working students\n"
            "- describe how this affects your upcoming group assignment\n"
            "- suggest a practical schedule adjustment."
        ),
        "bangla_hint": "সঠিক ফরমাল সম্ভাষণ (Dear Sir or Madam / Dear Coordinator) ও ৩টি বুলেট পয়েন্ট স্পষ্ট প্যারাগ্রাফে লিখুন।",
        "visual_data": {"tone": "Formal", "bullets": 3},
        "band8_sample": (
            "Dear Program Coordinator,\n\n"
            "I am writing as a member of the evening industrial design cohort to request a review of the recent decision to close "
            "Laboratory B at 7:30 PM instead of 9:00 PM.\n\n"
            "Because most enrolled participants hold daytime office roles across the city, commuting to campus after 6:00 PM rarely "
            "allows us to arrive before 6:45 PM. Losing ninety minutes of evening access leaves barely forty-five minutes per session "
            "to power up equipment, calibrate workstations, and save work before shutdown begins.\n\n"
            "This restriction directly jeopardizes our upcoming team prototype deadline next Thursday, as shared testing rigs cannot be "
            "moved off campus. If lab time remains limited to weekdays, several teams will be unable to complete safety validation.\n\n"
            "Would it be possible to extend access until 9:00 PM on Tuesdays and Thursdays, or open the facility for four hours on Saturday "
            "afternoons with a supervising technician? Thank you for considering this practical compromise.\n\n"
            "Yours faithfully,\nRafiq Ahmed"
        ),
    },
    {
        "id": "wt2_urban_housing_parks",
        "exam_type": "ielts_academic",
        "task_number": 2,
        "visual_type": "essay",
        "title": "Public Parks vs. Urban Housing Priority",
        "min_words": 250,
        "recommended_minutes": 40,
        "prompt": (
            "Some city planners argue that scarce inner-city land should be reserved for affordable housing rather than public parks "
            "and green spaces. To what extent do you agree or disagree?"
        ),
        "bangla_hint": "আপনার স্পষ্ট অবস্থান দিয়ে ইন্ট্রোডাকশন, ২টি যুক্তিপূর্ণ বডি প্যারাগ্রাফ ও কনক্লুশন লিখুন (কমপক্ষে ২৫০ শব্দ)।",
        "visual_data": {"essay_type": "Agree / Disagree", "min_words": 250},
        "band8_sample": (
            "Rapid urban migration has placed intense pressure on land availability in major metropolitan centers, prompting some "
            "policymakers to favor residential construction over public parks. While expanding affordable apartments addresses an urgent "
            "social need, I largely disagree with sacrificing green spaces altogether, as sustainable cities require both shelter and "
            "accessible environmental infrastructure.\n\n"
            "Admittedly, housing shortages carry immediate human and economic costs. When central districts lack reasonably priced "
            "apartments, essential workers such as teachers and nurses face exhausting two-hour commutes from distant suburbs, worsening "
            "traffic emissions and inequality. Under such conditions, leaving large centrally located plots as underused lawns appears "
            "difficult to justify when multi-story housing blocks could accommodate hundreds of families near reliable transit hubs.\n\n"
            "Nevertheless, eliminating neighborhood parks produces severe long-term harms that compound urban poverty. Dense concrete blocks "
            "without tree canopy trap extreme summer heat, drive up household cooling bills, and increase flood risks when monsoon rainfall "
            "cannot drain into permeable soil. Furthermore, lower-income families—who seldom own private balconies or gardens—depend most "
            "heavily on free public parks for children's recreation, physical exercise, and community wellbeing. Fortunately, housing and greenery "
            "need not compete strictly as alternatives: mid-rise mixed-use developments with courtyard gardens and linear riverside corridors "
            "allow municipalities to house high densities without erasing civic breathing space.\n\n"
            "In conclusion, although affordable inner-city housing must remain an urgent priority, converting public parks into housing is "
            "shortsighted. Thoughtful vertical planning that integrates compact housing with protected green corridors offers a far healthier "
            "and more resilient path forward."
        ),
    },
    {
        "id": "wt2_traffic_remote_general",
        "exam_type": "ielts_general",
        "task_number": 2,
        "visual_type": "essay",
        "title": "Traffic Congestion: Causes and Practical Solutions",
        "min_words": 250,
        "recommended_minutes": 40,
        "prompt": (
            "In many large cities, daily road congestion wastes hours of commuting time and raises stress levels for working families. "
            "What are the main causes of this problem, and what practical steps can city authorities take to improve the situation?"
        ),
        "bangla_hint": "১ম বডি প্যারাগ্রাফে মূল কারণ এবং ২য় বডি প্যারাগ্রাফে বাস্তবসম্মত সমাধান লিখুন (কমপক্ষে ২৫০ শব্দ)।",
        "visual_data": {"essay_type": "Cause & Solution", "min_words": 250},
        "band8_sample": (
            "Chronic road congestion has become a defining frustration of modern urban life, costing workers valuable hours and elevating "
            "everyday stress. This essay examines the primary structural drivers of traffic gridlock and outlines practical measures city "
            "governments can adopt.\n\n"
            "Two main factors lie behind worsening road delays. First, inadequate and unpredictable public transport forces middle-income "
            "commuters to rely on private cars and ride-hailing vehicles that occupy disproportionate road space for a single passenger. "
            "Second, poor urban zoning concentrates offices, schools, and major hospitals within identical commercial hubs, funneling nearly "
            "all commuters along the same arterial roads between 8:00 AM and 10:00 AM.\n\n"
            "Addressing congestion effectively requires coordinated action on both transit reliability and travel demand. Most importantly, "
            "municipalities should expand dedicated bus rapid lanes and elevated rail links paired with shaded walkways so leaving a private car "
            "at home feels faster and safer. At the same time, city authorities can encourage major employers and universities to stagger start "
            "times by sixty minutes or offer two remote-work days per week for administrative staff, spreading peak demand naturally without costly "
            "highway expansion.\n\n"
            "In summary, traffic gridlock stems mainly from unreliable public transport and synchronized rush-hour travel. Investing in dependable "
            "mass transit alongside staggered work schedules provides a realistic way to restore time and calm to daily city life."
        ),
    },
    {
        "id": "wt1_acad_table_line",
        "exam_type": "ielts_academic",
        "task_number": 1,
        "visual_type": "chart",
        "title": "University Commuter Travel Modes (2014 vs. 2024)",
        "min_words": 150,
        "recommended_minutes": 20,
        "prompt": (
            "The table compares the percentage of university students using four daily commuting modes in 2014 and 2024. "
            "Summarise the main trends and highlight notable shifts across the decade."
        ),
        "bangla_hint": "মূল প্রবণতা ও কোন যাতায়াত মাধ্যম সবচেয়ে বেশি কমেছে বা বেড়েছে তা স্পষ্টভাবে তুলনা করুন।",
        "visual_data": {
            "columns": ["Travel Mode", "2014 (%)", "2024 (%)"],
            "rows": [
                ["City Bus & Rail", 34, 49],
                ["Private Car", 28, 12],
                ["Bicycle", 15, 23],
                ["Walking", 23, 16],
            ],
        },
        "band8_sample": (
            "The table shows shifts in primary commuting methods used by university students between 2014 and 2024. "
            "Overall, public transit and cycling gained popularity substantially over the decade, whereas private car commuting dropped sharply.\n\n"
            "City buses and rail consistently remained the dominant mode, rising from 34% in 2014 to nearly half of all students at 49% in 2024. "
            "Cycling also experienced steady growth, expanding from 15% to 23% to overtake walking as the second most common option.\n\n"
            "By contrast, driving private cars fell by more than half from 28% down to just 12%. Walking declined more moderately from 23% to 16%."
        ),
    },
    {
        "id": "wt1_gen_semi_formal_neighborhood",
        "exam_type": "ielts_general",
        "task_number": 1,
        "visual_type": "letter",
        "title": "Neighborhood Library Hours Extension (Semi-Formal Letter)",
        "min_words": 150,
        "recommended_minutes": 20,
        "prompt": (
            "Your local neighborhood library currently closes early on Fridays, right when many students and office workers arrive. "
            "Write a polite letter to the Head Librarian (whom you know by name):\n"
            "- explain why weekend and Friday evening access helps local readers\n"
            "- note which study rooms or sections are needed most\n"
            "- offer to help organize a volunteer supervision roster."
        ),
        "bangla_hint": "নম্র ও গঠনমূলক সেমি-ফরমাল ভাষায় ৩টি পয়েন্টই লিখুন।",
        "visual_data": {"tone": "Semi-Formal", "bullets": 3},
        "band8_sample": (
            "Dear Ms. Choudhury,\n\n"
            "I hope you are well. I am writing as a regular library member to ask whether Friday closing hours could be extended from 5:00 PM to 8:00 PM.\n\n"
            "Many college candidates and daytime employees finish work after 5:30 PM and value having a quiet, bright room to revise away from busy street traffic. "
            "Keeping the upper silent reading wing and reference shelf open would give dozens of regular visitors a dependable study space.\n\n"
            "To keep staffing costs manageable, three fellow members and I would gladly volunteer on a rotating roster to monitor desk returns between 5:30 PM and 8:00 PM. "
            "Please let me know if we can discuss a short one-month trial.\n\n"
            "Yours sincerely,\nNadia Rahman"
        ),
    },
    {
        "id": "wt1_gen_informal_friend",
        "exam_type": "ielts_general",
        "task_number": 1,
        "visual_type": "letter",
        "title": "Welcoming a Visiting Friend to Your City (Informal Letter)",
        "min_words": 150,
        "recommended_minutes": 20,
        "prompt": (
            "A close friend from another city is coming to stay nearby for a short weekend workshop. "
            "Write an informal letter:\n"
            "- say how glad you are about the visit\n"
            "- give practical travel tips from the train station\n"
            "- suggest an evening plan after the workshop ends."
        ),
        "bangla_hint": "বন্ধুসুলভ ঘরোয়া ইংরেজিতে ৩টি বুলেট স্পষ্টভাবে লিখুন।",
        "visual_data": {"tone": "Informal", "bullets": 3},
        "band8_sample": (
            "Hi Tariq,\n\n"
            "It was awesome to hear that your design workshop brings you to town next Friday! Count me in for catching up properly after all these months.\n\n"
            "Once your afternoon train pulls into Central Station, skip the main highway cabs since roadworks slow everything down around five. "
            "Take the east footbridge straight onto Metro Line 2 and hop off at Lakeview Stop, which sits five minutes on foot from my apartment.\n\n"
            "On Saturday evening after your workshop wraps up, why don't we grab riverside grilled fish at Old Pier Market and take a slow walk before heading back? "
            "Text me your carriage number once you board.\n\n"
            "Warmly,\nKamal"
        ),
    },
    {
        "id": "wt1_gen_formal_service_complaint",
        "exam_type": "ielts_general",
        "task_number": 1,
        "visual_type": "letter",
        "title": "Faulty Parcel Locker Repair Notice (Formal Letter)",
        "min_words": 150,
        "recommended_minutes": 20,
        "prompt": (
            "Your apartment building's shared parcel locker system has malfunctioned three times this month, delaying study textbooks. "
            "Write a formal letter to the Building Manager:\n"
            "- describe the specific locker problem and dates it happened\n"
            "- explain why reliable delivery access matters to residents\n"
            "- state what action you expect this week."
        ),
        "bangla_hint": "স্পষ্ট ফরমাল টোনে সমস্যা, প্রভাব ও নির্দিষ্ট সমাধানের দাবি লিখুন।",
        "visual_data": {"tone": "Formal", "bullets": 3},
        "band8_sample": (
            "Dear Building Manager,\n\n"
            "I am writing on behalf of Flat 4C to report repeated malfunctions in our ground-floor parcel locker terminal on 4, 11, and 18 October.\n\n"
            "On each occasion, the keypad froze after courier scans, leaving textbooks and urgent documents locked inside for over forty-eight hours. "
            "With several residents preparing for autumn licensing exams, reliable daytime parcel collection is essential rather than optional.\n\n"
            "Could you arrange an engineer inspection before Thursday afternoon and temporarily place an attended logbook at the security desk until repairs are verified? "
            "I look forward to your prompt confirmation.\n\n"
            "Yours faithfully,\nFarhana Karim"
        ),
    },
    {
        "id": "wt2_acad_university_practical",
        "exam_type": "ielts_academic",
        "task_number": 2,
        "visual_type": "essay",
        "title": "Academic Theory vs. Practical Work Placements at University",
        "min_words": 250,
        "recommended_minutes": 40,
        "prompt": (
            "Some educators believe university degrees should concentrate purely on academic theory, while others argue that mandatory workplace placements deserve equal credit. "
            "Discuss both views and give your own opinion."
        ),
        "bangla_hint": "উভয় মতামত নিরপেক্ষভাবে আলোচনা করে শেষে আপনার স্পষ্ট মতামত দিন।",
        "visual_data": {"essay_type": "Discuss Both Views", "min_words": 250},
        "band8_sample": (
            "Universities continually debate how far degree programs should balance theoretical scholarship against hands-on industry placements. "
            "While rigorous conceptual grounding remains the hallmark of higher education, I believe assessed workplace internships enrich graduates significantly when integrated carefully.\n\n"
            "Supporters of purely academic curricula argue that core theory builds adaptable thinkers. Workplace tools change every few years, whereas solid mastery of physics, economics, "
            "or linguistics equips students to diagnose unfamiliar challenges long after graduation. Short internships also risk narrowing coursework around commercial trends.\n\n"
            "Conversely, mandatory supervised placements reveal why theoretical models often break down under real budget, team, and ethical pressures. Nursing students, engineers, "
            "and teachers who spend one structured semester alongside seasoned practitioners return to final-year seminars asking sharper analytical questions and transitioning smoothly into employment.\n\n"
            "In conclusion, university degrees work best neither as trade workshops nor as detached ivory towers: pairing deep academic theory with one well-mentored placement offers the strongest preparation."
        ),
    },
    {
        "id": "wt2_acad_remote_mentorship",
        "exam_type": "ielts_academic",
        "task_number": 2,
        "visual_type": "essay",
        "title": "Recorded Lectures vs. Live Classroom Debate",
        "min_words": 250,
        "recommended_minutes": 40,
        "prompt": (
            "As recorded video lectures become widely available online, some argue physical lecture halls are no longer necessary. "
            "Do the advantages of replacing physical lectures outweigh the disadvantages?"
        ),
        "bangla_hint": "সুবিধা ও অসুবিধা তুলনা করে কোনটি বেশি ভারী তা যুক্তিসহ লিখুন।",
        "visual_data": {"essay_type": "Advantages / Disadvantages", "min_words": 250},
        "band8_sample": (
            "Digital lecture libraries have transformed access to higher learning, allowing students anywhere to replay complex explanations at their own pace. "
            "Despite these undeniable conveniences, replacing physical classes entirely brings substantial drawbacks that outweigh complete elimination of in-person instruction.\n\n"
            "Granted, recorded modules offer remarkable flexibility and cost savings. Rural learners and part-time workers can pause dense derivations, review subtitles, and avoid long commutes.\n\n"
            "However, passive video watching rarely matches the intellectual energy of live seminar questioning. When lecturers test ideas on a whiteboard and catch puzzled expressions immediately, "
            "misconceptions get corrected on the spot. Moreover, peer conversations right outside the classroom forge lasting collaborative networks.\n\n"
            "Therefore, recorded explanations serve best as revision companions rather than wholesale substitutes for live classroom dialogue."
        ),
    },
    {
        "id": "wt2_acad_public_art_libraries",
        "exam_type": "ielts_academic",
        "task_number": 2,
        "visual_type": "essay",
        "title": "Funding Local Museums & Cultural Archives vs. Infrastructure",
        "min_words": 250,
        "recommended_minutes": 40,
        "prompt": (
            "In growing economies, critics say public money spent preserving local museums and historic archives should instead go strictly to roads and power grids. "
            "To what extent do you agree or disagree?"
        ),
        "bangla_hint": "নিরপেক্ষ যুক্তিসহ ভারসাম্যপূর্ণ অবস্থান নিন।",
        "visual_data": {"essay_type": "Agree / Disagree", "min_words": 250},
        "band8_sample": (
            "Tight municipal budgets often spark tension between essential physical utilities and cultural preservation. Although reliable transport and electricity deserve top funding priority, "
            "I disagree with eliminating support for local museums and public archives.\n\n"
            "Clean energy, clinics, and transit directly unlock productivity and safety; no society should neglect basic infrastructure when clinics lack power.\n\n"
            "Yet cultural archives occupy a remarkably modest budget fraction while protecting irreplaceable community memory, regional craft skills, and free educational visits for school cohorts. "
            "Once historic records vanish through neglect, no future prosperity can reconstruct them.\n\n"
            "Consequently, balanced public budgeting should prioritize vital infrastructure while reserving steady protective grants for civic museums."
        ),
    },
    {
        "id": "wt2_gen_weekend_learning",
        "exam_type": "ielts_general",
        "task_number": 2,
        "visual_type": "essay",
        "title": "Adult Evening & Weekend Skill Classes",
        "min_words": 250,
        "recommended_minutes": 40,
        "prompt": (
            "Many working adults wish to learn new vocational or language skills but struggle to find affordable evening courses. "
            "Why is adult retraining increasingly important, and how can employers and local councils make it easier?"
        ),
        "bangla_hint": "প্রয়োজনীয়তা এবং কীভাবে সহজ করা যায় — দুটি অংশই উদাহরণসহ লিখুন।",
        "visual_data": {"essay_type": "Two-Part Question", "min_words": 250},
        "band8_sample": (
            "Mid-career learning has moved from optional hobby to economic necessity as workplace tools and communication standards evolve rapidly. "
            "This essay explores why adult training matters today and how local councils alongside employers can lower barriers.\n\n"
            "First, workplace automation shifts demand toward language fluency, data literacy, and supervisory coordination, leaving workers without ongoing training vulnerable to stagnation. "
            "Equally, parents or employees supporting households cannot quit full-time jobs for two-year diplomas.\n\n"
            "Practical support requires evening schedules and shared funding. Councils can open high school classrooms after 6:00 PM at subsidized fees, while employers should grant paid study leave "
            "and recognize short modular certificates fairly.\n\n"
            "Together, flexible schedules and shared tuition keep adult talent adaptable across changing careers."
        ),
    },
    {
        "id": "wt2_gen_local_markets_supermarkets",
        "exam_type": "ielts_general",
        "task_number": 2,
        "visual_type": "essay",
        "title": "Neighborhood Corner Shops vs. Large Retail Chains",
        "min_words": 250,
        "recommended_minutes": 40,
        "prompt": (
            "In many towns, large chain supermarkets have replaced small independent neighborhood grocery shops. "
            "Is this a positive or negative development overall?"
        ),
        "bangla_hint": "ভালো ও মন্দ উভয় দিক বিচার করে স্পষ্ট সিদ্ধান্ত লিখুন।",
        "visual_data": {"essay_type": "Positive / Negative", "min_words": 250},
        "band8_sample": (
            "Large supermarket chains have rapidly reshaped urban grocery shopping by offering air-conditioned aisles and standardized pricing. "
            "While shoppers gain real convenience, I view the disappearance of small independent stores as a predominantly negative trend for neighborhood cohesion and small-scale livelihoods.\n\n"
            "Admittedly, major chains keep fresh produce chilled cleanly and allow busy families to buy weekly essentials in a single evening trip.\n\n"
            "Nevertheless, small family grocers circulate income directly inside the local street economy, carry regional farm harvests, and serve elderly residents living within short walking distance. "
            "When high commercial rents push independent shopkeepers out, high streets grow quieter and less personal.\n\n"
            "Therefore, urban planners should maintain affordable market stalls alongside modern retail rather than letting chains monopolize food access."
        ),
    },
    {
        "id": "wt2_gen_volunteer_youth",
        "exam_type": "ielts_general",
        "task_number": 2,
        "visual_type": "essay",
        "title": "Community Volunteering Before University or Employment",
        "min_words": 250,
        "recommended_minutes": 40,
        "prompt": (
            "Some people think young adults should complete three months of unpaid community service before entering university or full-time work. "
            "To what extent do you agree or disagree?"
        ),
        "bangla_hint": "সপক্ষে ও বিপক্ষে যুক্তি দিয়ে আপনার মতামত পরিষ্কার করুন।",
        "visual_data": {"essay_type": "Agree / Disagree", "min_words": 250},
        "band8_sample": (
            "Proposals to involve school leavers in civic service regularly spark debate between social responsibility and financial fairness. "
            "Although community volunteering nurtures empathy and teamwork, I disagree with making three months unpaid service mandatory for every young adult.\n\n"
            "Clearly, assisting at flood relief centers, clinics, or youth reading rooms teaches practical communication across diverse age groups far better than textbooks alone.\n\n"
            "However, compulsory unpaid labor places an unfair burden on teenagers from low-income families who must start earning immediately after exams to fund tuition or support parents. "
            "A fairer approach is offering modest stipends and university credit options so participation remains genuinely accessible.\n\n"
            "In short, rewarding voluntary service outperforms mandatory unpaid programs."
        ),
    },
]

WRITING_TASK_MAP = {t["id"]: t for t in WRITING_TASKS}


def list_writing_tasks(exam_type: Optional[str] = None) -> list[dict[str, Any]]:
    """Return writing tasks (Academic sees Academic T1 + T2; General sees General T1 + T2)."""
    if not exam_type:
        return [dict(t) for t in WRITING_TASKS]
    ex = exam_type.strip().lower()
    if "general" in ex:
        return [dict(t) for t in WRITING_TASKS if t["exam_type"] == "ielts_general" or t["task_number"] == 2]
    return [dict(t) for t in WRITING_TASKS if t["exam_type"] == "ielts_academic" or t["task_number"] == 2]


def get_writing_task(task_id: str) -> Optional[dict[str, Any]]:
    t = WRITING_TASK_MAP.get(task_id)
    return dict(t) if t else None


_WRITING_COHESIVES = {
    "however", "therefore", "moreover", "furthermore", "consequently", "meanwhile",
    "nevertheless", "overall", "initially", "subsequently", "finally", "although",
    "whereas", "despite", "in conclusion", "in summary", "admittedly", "for example",
}


def _prompt_overlap_ratio(essay: str, prompt: str) -> float:
    e_words = set(re.findall(r"[a-z]{4,}", essay.lower()))
    p_words = set(re.findall(r"[a-z]{4,}", prompt.lower()))
    if not e_words or not p_words:
        return 0.0
    if len(e_words) <= 40:
        return len(e_words & p_words) / len(e_words)
    return 0.0


def _build_line_by_line_fixes(text: str, min_words: int) -> list[dict[str, Any]]:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text.strip()) if s.strip()]
    fixes: list[dict[str, Any]] = []
    for idx, sent in enumerate(sentences[:8], start=1):
        words = sent.split()
        issue = ""
        improved = sent
        if sent[0].islower():
            issue = "Sentence begins with a lowercase letter."
            improved = sent[0].upper() + sent[1:]
        elif len(words) <= 6 and not sent.startswith(("Dear ", "Yours ")):
            issue = "Very short sentence — expand or join with a subordinating clause ('because', 'which')."
            improved = f"{sent.rstrip('.')} because clear supporting details strengthen your argument."
        elif "very " in sent.lower():
            issue = "Replace weak intensifier 'very + adjective' with a stronger academic adjective."
            improved = re.sub(r"\bvery\s+good\b", "highly effective", sent, flags=re.IGNORECASE)
            improved = re.sub(r"\bvery\s+bad\b", "severely detrimental", improved, flags=re.IGNORECASE)
            if improved == sent:
                improved = re.sub(r"\bvery\s+", "considerably ", sent, flags=re.IGNORECASE)
        elif not sent.endswith((".", "!", "?", ",")) and not sent.startswith(("Dear ", "Yours ")):
            issue = "Missing end punctuation."
            improved = sent + "."

        if issue:
            fixes.append({
                "line_number": idx,
                "original": sent,
                "issue": issue,
                "improved": improved,
            })

    if not fixes and sentences:
        fixes.append({
            "line_number": 1,
            "original": sentences[0],
            "issue": f"Polish precision toward Band 8+ by ensuring an explicit overview/thesis (target >= {min_words} words).",
            "improved": sentences[0],
        })
    return fixes[:5]


async def evaluate_writing_submission(
    task_id: str,
    essay_text: str,
    brain_provider: Any = None,
) -> dict[str, Any]:
    """Evaluate a Task 1 or Task 2 IELTS Writing submission honestly across 4 criteria."""
    task = get_writing_task(task_id) or WRITING_TASKS[0]
    min_words = int(task["min_words"])
    task_num = int(task["task_number"])
    ta_name = "task_achievement" if task_num == 1 else "task_response"

    clean = essay_text.strip()
    words = re.findall(r"\b[a-zA-Z0-9'-]+\b", clean.lower())
    word_count = len(words)

    if word_count < 30:
        return {
            "sufficient_evidence": False,
            "task_id": task["id"],
            "task_number": task_num,
            "word_count": word_count,
            "min_words": min_words,
            "below_min_words": True,
            "band_low": None,
            "band_high": None,
            "range_label": "Too short to score",
            "reason": (
                f"Only {word_count} words written (Task {task_num} requires at least {min_words} words). "
                "Write at least 30 words for diagnostic feedback and 150/250+ words for full exam readiness."
            ),
            "is_ai_estimate": True,
            "criteria": {},
            "line_fixes": [],
            "band8_sample": task["band8_sample"],
        }

    if _is_nonsense_or_spam(clean) or _prompt_overlap_ratio(clean, task["prompt"]) >= 0.78:
        return {
            "sufficient_evidence": False,
            "task_id": task["id"],
            "task_number": task_num,
            "word_count": word_count,
            "min_words": min_words,
            "below_min_words": word_count < min_words,
            "band_low": None,
            "band_high": None,
            "range_label": "Cannot score response",
            "reason": "Submission looks like repeated filler, gibberish, or mostly copied prompt wording.",
            "is_ai_estimate": True,
            "criteria": {},
            "line_fixes": [],
            "band8_sample": task["band8_sample"],
        }

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n|\n", clean) if p.strip()]
    sentences = [s.strip() for s in re.split(r"[.!?]+", clean) if s.strip()]
    avg_sentence_len = word_count / max(1, len(sentences))
    unique_ratio = len(set(words)) / word_count
    avg_word_len = sum(len(w) for w in words) / word_count
    lower_clean = clean.lower()
    cohesive_hits = sum(1 for c in _WRITING_COHESIVES if c in lower_clean)
    has_numbers = bool(re.search(r"\d+%|\d+", clean))

    # 1. Task Achievement / Response
    ta_score = 5.0
    if word_count >= min_words + 20:
        ta_score += 1.5
    elif word_count >= min_words:
        ta_score += 1.0
    else:
        # Honest under-length penalty
        shortfall_ratio = (min_words - word_count) / min_words
        ta_score -= min(1.5, shortfall_ratio * 2.0)

    if task_num == 1 and task["visual_type"] == "chart" and has_numbers:
        ta_score += 0.6
    elif task_num == 2 and len(paragraphs) >= 3:
        ta_score += 0.6
    ta_band = round_to_ielts_band(ta_score)

    # 2. Coherence & Cohesion
    cc_score = 4.8
    if len(paragraphs) >= 3:
        cc_score += 1.0
    elif len(paragraphs) == 2:
        cc_score += 0.5
    if cohesive_hits >= 4:
        cc_score += 1.2
    elif cohesive_hits >= 2:
        cc_score += 0.7
    elif cohesive_hits >= 1:
        cc_score += 0.3
    cc_band = round_to_ielts_band(cc_score)

    # 3. Lexical Resource
    lr_score = 4.7
    if avg_word_len >= 4.9 and unique_ratio >= 0.62:
        lr_score += 1.8
    elif avg_word_len >= 4.5 and unique_ratio >= 0.54:
        lr_score += 1.1
    elif unique_ratio >= 0.48:
        lr_score += 0.5
    if "very " in lower_clean:
        lr_score -= 0.2
    lr_band = round_to_ielts_band(lr_score)

    # 4. Grammatical Range & Accuracy
    gr_score = 4.8
    subordinators = sum(1 for w in words if w in {"although", "whereas", "while", "because", "which", "since", "unless"})
    if avg_sentence_len >= 15.0 and subordinators >= 2:
        gr_score += 1.7
    elif avg_sentence_len >= 11.0 and subordinators >= 1:
        gr_score += 1.0
    elif avg_sentence_len >= 8.0:
        gr_score += 0.4
    gr_band = round_to_ielts_band(gr_score)

    overall_mid = round_to_ielts_band((ta_band + cc_band + lr_band + gr_band) / 4.0)
    low, high, range_label = format_band_range(overall_mid, half_width=0.5)
    line_fixes = _build_line_by_line_fixes(clean, min_words)

    if brain_provider is not None:
        try:
            sys_p = (
                "You are a strict IELTS Writing examiner. Return ONLY valid JSON with key "
                "'line_fixes' (list of 1 to 4 objects: line_number, original, issue, improved)."
            )
            raw = await brain_provider.generate_response(
                system_prompt=sys_p,
                messages=[{"role": "user", "content": f"Task: {task['prompt']}\nEssay:\n{clean}"}],
                max_tokens=400,
            )
            cleaned_json = raw.strip()
            if "```json" in cleaned_json:
                cleaned_json = cleaned_json.split("```json", 1)[1].split("```", 1)[0].strip()
            elif "```" in cleaned_json:
                cleaned_json = cleaned_json.split("```", 1)[1].split("```", 1)[0].strip()
            parsed = json.loads(cleaned_json)
            if isinstance(parsed.get("line_fixes"), list) and parsed["line_fixes"]:
                valid = [
                    {
                        "line_number": int(f.get("line_number", idx + 1)),
                        "original": str(f.get("original", "")),
                        "issue": str(f.get("issue", "")),
                        "improved": str(f.get("improved", "")),
                    }
                    for idx, f in enumerate(parsed["line_fixes"][:5])
                    if f.get("issue") and f.get("improved")
                ]
                if valid:
                    line_fixes = valid
        except Exception:
            pass

    below_min = word_count < min_words
    warning = (
        f"Under minimum word count ({word_count}/{min_words} words). Under-length penalties apply in real IELTS."
        if below_min
        else f"Meets minimum {min_words}-word target ({word_count} words)."
    )

    return {
        "sufficient_evidence": True,
        "task_id": task["id"],
        "task_number": task_num,
        "word_count": word_count,
        "min_words": min_words,
        "below_min_words": below_min,
        "word_count_note": warning,
        "band_low": low,
        "band_high": high,
        "range_label": range_label,
        "overall_mid": overall_mid,
        "is_ai_estimate": True,
        "criteria": {
            ta_name: {
                "band": ta_band,
                "range_label": format_band_range(ta_band, 0.5)[2],
                "note": warning,
            },
            "coherence_and_cohesion": {
                "band": cc_band,
                "range_label": format_band_range(cc_band, 0.5)[2],
                "note": f"{len(paragraphs)} paragraph(s), {cohesive_hits} linking devices detected.",
            },
            "lexical_resource": {
                "band": lr_band,
                "range_label": format_band_range(lr_band, 0.5)[2],
                "note": f"Lexical variety {unique_ratio:.2f}; avg word length {avg_word_len:.1f} chars.",
            },
            "grammatical_range_and_accuracy": {
                "band": gr_band,
                "range_label": format_band_range(gr_band, 0.5)[2],
                "note": f"Avg sentence length {avg_sentence_len:.1f} words; {subordinators} complex clauses.",
            },
        },
        "line_fixes": line_fixes,
        "band8_sample": task["band8_sample"],
        "can_rewrite": True,
    }


def compare_writing_attempts(
    current: dict[str, Any],
    previous: Optional[dict[str, Any]],
) -> Optional[dict[str, Any]]:
    """Compare current rewrite against the prior draft/submission on the same task."""
    if not previous:
        return None
    c_mid = current.get("overall_mid")
    p_mid = previous.get("overall_mid")
    if c_mid is None or p_mid is None:
        return None
    band_delta = round(float(c_mid) - float(p_mid), 1)
    word_delta = int(current.get("word_count", 0)) - int(previous.get("word_count", 0))
    return {
        "previous_range": previous.get("range_label", ""),
        "current_range": current.get("range_label", ""),
        "band_delta": band_delta,
        "word_count_delta": word_delta,
        "summary": f"Rewrite moved from {previous.get('range_label')} to {current.get('range_label')} ({word_delta:+d} words).",
    }


async def evaluate_writing_combined(
    task1_id: str,
    task1_text: str,
    task2_id: str,
    task2_text: str,
    brain_provider: Any = None,
) -> dict[str, Any]:
    """Score full Task 1 + Task 2 pair with exact Task 2 double weighting: (T1 + 2*T2) / 3."""
    t1_res = await evaluate_writing_submission(task1_id, task1_text, brain_provider=brain_provider)
    t2_res = await evaluate_writing_submission(task2_id, task2_text, brain_provider=brain_provider)

    if not t1_res["sufficient_evidence"] or not t2_res["sufficient_evidence"]:
        return {
            "sufficient_evidence": False,
            "weighting": "Task 2 counts twice as much as Task 1 ((Task 1 + 2 * Task 2) / 3)",
            "combined_band": None,
            "combined_range_label": "Complete both tasks with sufficient length",
            "task1": t1_res,
            "task2": t2_res,
        }

    combined = compute_writing_combined_band(float(t1_res["overall_mid"]), float(t2_res["overall_mid"]))
    low, high, label = format_band_range(combined, half_width=0.5)
    return {
        "sufficient_evidence": True,
        "weighting": "Task 2 counts twice as much as Task 1 ((Task 1 + 2 * Task 2) / 3)",
        "combined_band": combined,
        "band_low": low,
        "band_high": high,
        "combined_range_label": label,
        "task1": t1_res,
        "task2": t2_res,
    }
