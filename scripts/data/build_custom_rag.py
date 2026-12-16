"""Write data/custom_rag/docs.jsonl and queries.jsonl.

The corpus is hand-written, benign and fictional where it names companies or products.
Run from the repo root:  python3 -I scripts/data/build_custom_rag.py
Checks: 60-150 words per doc, unique ids, every answer appears verbatim in its gold doc.
"""
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "data" / "custom_rag"

DOCS = [
    # ---------------- fictional company policies ----------------
    ("pol-01", "policy", "Larkspur Analytics remote work policy",
     "Larkspur Analytics employees may work remotely for up to three days per week once they "
     "have completed their probation period. Everyone is expected to be reachable during the "
     "company's core hours of 10:00 to 15:00 in their local time zone. Remote days must be "
     "registered in advance through the HubDesk portal so that desk booking and fire-safety "
     "headcounts stay accurate. Managers may ask a team member to come in on a remote day for "
     "workshops or client visits, giving at least 48 hours of notice. Fully remote arrangements "
     "are possible only with written approval from the department head."),
    ("pol-02", "policy", "Larkspur Analytics expense policy",
     "Business expenses at Larkspur Analytics are reimbursed when they are reasonable and "
     "supported by an itemised receipt. Meals while travelling are capped at $65 per day, "
     "including tips. Receipts must be uploaded to the expense system within 30 days of "
     "purchase; claims submitted later are rejected automatically. Each claim is approved by the "
     "employee's line manager, and any single expense above $500 also needs sign-off from the "
     "finance director. Alcohol, personal entertainment and traffic fines are never "
     "reimbursable. Corporate cards should be used for hotels and flights whenever possible."),
    ("pol-03", "policy", "Larkspur Analytics parental leave",
     "Larkspur Analytics offers 18 weeks of fully paid leave to the primary caregiver after the "
     "birth or adoption of a child. The secondary caregiver receives 6 weeks of fully paid leave, "
     "which can be taken in up to two blocks within the first year. Employees become eligible "
     "after six months of service. To start leave, notify the People team at least eight weeks "
     "before the expected date and submit the leave form on HubDesk. During leave, health "
     "benefits and pension contributions continue as normal, and a phased return of up to four "
     "weeks at reduced hours is available."),
    ("pol-04", "policy", "Larkspur Analytics travel policy",
     "All business travel at Larkspur Analytics is booked through the Skyline Travel Desk, which "
     "applies the negotiated company rates. Employees fly economy on flights shorter than six "
     "hours; for flights of six hours or more, premium economy may be booked. Hotel stays are "
     "capped at $220 per night in most cities, with a higher cap of $300 in London, New York and "
     "Tokyo. Trains are preferred over flights for journeys under four hours. Travellers must "
     "share their itinerary with their manager and complete the travel risk check before any "
     "international trip."),
    ("pol-05", "policy", "Larkspur Analytics information security policy",
     "Every Larkspur Analytics account must be protected by a password of at least 14 "
     "characters and by multi-factor authentication. Passwords are stored in the company's "
     "approved password manager, Keystone Vault, and must never be reused across services. "
     "Laptops lock automatically after five minutes of inactivity and use full-disk encryption. "
     "Suspected phishing messages should be reported with the Report button in the mail client "
     "rather than forwarded. Company data may only be stored on approved cloud services, and "
     "USB storage devices are blocked on all managed machines."),
    ("pol-06", "policy", "Brightwater Foods returns policy",
     "Customers of Brightwater Foods can return unopened, non-perishable items within 45 days of "
     "delivery for a full refund. Items must be returned in their original packaging together "
     "with the packing slip. Fresh and chilled products cannot be returned, but if they arrive "
     "damaged or spoiled, customers should contact support within 48 hours and include a photo. "
     "Once a return reaches the warehouse, the refund is issued to the original payment method "
     "within 7 business days. Return shipping is free when the return is caused by an error on "
     "Brightwater's side."),
    ("pol-07", "policy", "Brightwater Foods shipping policy",
     "Brightwater Foods ships to all addresses in the continental United States. Standard "
     "delivery takes three to five business days and is free on orders over $49; smaller orders "
     "pay a flat fee of $6.95. Express next-day delivery is available for orders placed before "
     "2 p.m. Eastern time from Monday to Thursday. Chilled items are packed in recyclable "
     "insulated boxes with gel packs that keep them cold for up to 48 hours. Customers receive a "
     "tracking link by text message as soon as the parcel leaves the warehouse."),
    ("pol-08", "policy", "Brightwater Foods Harvest Points loyalty program",
     "Harvest Points is the free loyalty program of Brightwater Foods. Members earn one point for "
     "every dollar spent and double points on their birthday month. Every 500 points can be "
     "exchanged for a $10 voucher at checkout. Points expire 18 months after they are earned if "
     "they have not been used. Members also get early access to seasonal boxes and a free "
     "upgrade to express delivery twice a year. Points are not awarded on gift cards, taxes or "
     "delivery fees, and they cannot be transferred between accounts."),
    ("pol-09", "policy", "Corvane Logistics damaged parcel claims",
     "If a parcel delivered by Corvane Logistics arrives damaged, the sender or the recipient can "
     "file a claim within 10 days of delivery. The claim must include photos of the outer box, "
     "the inner packaging and the damaged goods, along with proof of value such as an invoice. "
     "Each claim receives a reference number beginning with CLM. Without a declared value, "
     "compensation is limited to $1,000 per parcel. Keep the packaging until the claim is "
     "closed, because an inspector may collect it. Most claims are decided within 15 business "
     "days."),
    ("pol-10", "policy", "Corvane Logistics driver safety rules",
     "Corvane Logistics drivers may drive for a maximum of nine hours in a single day. After four "
     "and a half hours of driving, a break of at least 45 minutes is mandatory, and it may be "
     "split into a 15-minute and a 30-minute break. Every vehicle receives a walk-around check "
     "before the first trip of the day, recorded in the FleetCheck app. Mobile phones may only "
     "be used hands-free. Any collision, however minor, must be reported to the depot "
     "supervisor before the end of the shift."),
    ("pol-11", "policy", "Larkspur Analytics onboarding",
     "New starters at Larkspur Analytics receive their laptop by courier five business days "
     "before their first day, already enrolled in device management. Each new hire is paired "
     "with an onboarding buddy from a different team who answers practical questions during the "
     "first month. The first week is a structured orientation programme called Launchpad, which "
     "covers the company's products, security training and the internal tools. By the end of "
     "the first 30 days, every new starter agrees a set of goals with their manager and "
     "completes the mandatory compliance modules."),
    ("pol-12", "policy", "Larkspur Analytics annual leave",
     "Full-time employees at Larkspur Analytics receive 25 days of paid annual leave per "
     "calendar year in addition to public holidays. Part-time employees receive a pro-rata "
     "amount. Up to five unused days can be carried over into the next year, but carried-over "
     "days must be taken by 31 March or they are lost. Leave requests longer than two weeks "
     "should be submitted at least one month in advance. The office closes between Christmas "
     "and New Year, and those three days are deducted from the annual allowance."),
    ("pol-13", "policy", "Brightwater Foods allergen policy",
     "Brightwater Foods prepares its ready meals in a kitchen that also handles peanuts, tree "
     "nuts, sesame, milk and eggs. Every product label lists the fourteen major allergens in "
     "bold, and products made on shared lines carry a may contain warning. Suppliers are "
     "audited every year and must notify Brightwater of any recipe change at least 30 days in "
     "advance. Customers with severe allergies are advised to contact the nutrition team before "
     "ordering. If a labelling error is discovered, affected customers are contacted by phone "
     "and email within 24 hours."),
    # ---------------- product manuals (fictional products) ----------------
    ("man-01", "manual", "AeroBrew X2 coffee maker: descaling",
     "Descale your AeroBrew X2 every 60 days, or sooner if you live in a hard-water area. Empty "
     "the drip tray and pour one sachet of AeroBrew descaling solution into the water tank, then "
     "fill it with 500 ml of fresh water. Place a large container under the spout and hold the "
     "Clean button for five seconds until the indicator blinks amber. The cycle takes about 25 "
     "minutes. When the light turns solid green, rinse the tank and run two cycles with plain "
     "water before brewing coffee again."),
    ("man-02", "manual", "AeroBrew X2 coffee maker: getting started",
     "The AeroBrew X2 has a removable 1.8-litre water tank and brews up to 12 cups at a time. "
     "Before first use, run one full cycle with plain water to rinse the system. Choose between "
     "three brew strengths, mild, regular and bold, using the Strength dial. The warming plate "
     "keeps coffee hot and switches off automatically after 30 minutes to save energy. You can "
     "programme a start time up to 24 hours in advance with the Timer button. Use medium-grind "
     "coffee and a size 4 paper filter for the best results."),
    ("man-03", "manual", "AeroBrew X2 coffee maker: error codes",
     "If the AeroBrew X2 display shows an error code, check this list before contacting support. "
     "E3 means the water tank is empty or not seated correctly; refill it and push it down until "
     "it clicks. E5 indicates that the filter basket is not closed. E7 means the heating element "
     "is overheating; unplug the machine and let it cool for 20 minutes. E9 signals that the "
     "machine needs descaling. If an error persists after these steps, note the serial number "
     "printed under the water tank before calling the helpline."),
    ("man-04", "manual", "Nimbus R5 robot vacuum: setup and Wi-Fi",
     "Place the Nimbus R5 charging dock against a wall with at least half a metre of clear space "
     "on each side. A full charge takes about four hours and gives up to 120 minutes of "
     "cleaning on standard power. To connect the robot to your home network, install the Nimbus "
     "Home app and follow the pairing steps; only 2.4 GHz networks are supported. If pairing "
     "fails or you change your router, reset the Wi-Fi connection by holding the Home and Spot "
     "buttons together for eight seconds until you hear a chime."),
    ("man-05", "manual", "Nimbus R5 robot vacuum: maintenance",
     "Empty the Nimbus R5 dust bin after every cleaning run and tap the filter clean once a "
     "week. Replace the HEPA filter every three months and the side brush every six months; the "
     "main roller brush lasts about a year. Wipe the cliff sensors on the underside with a dry "
     "cloth every two weeks so the robot does not mistake dark rugs for stairs. The Nimbus Home "
     "app tracks the remaining life of each part and sends a reminder when a replacement is "
     "due."),
    ("man-06", "manual", "TrailLite 40 tent: pitching instructions",
     "The TrailLite 40 is a two-person backpacking tent with a packed weight of 2.1 kg. Lay out "
     "the inner tent with the door facing away from the wind and peg down the four corners. The "
     "two aluminium poles are colour-coded: insert the red pole into the red corner sleeves and "
     "the grey pole into the grey ones, then clip the inner tent to the poles. Throw the flysheet "
     "over the top, match the colours again and tension the guy lines. The flysheet has a "
     "hydrostatic head of 3,000 mm."),
    ("man-07", "manual", "PulseBand 3 fitness tracker: basics",
     "The PulseBand 3 tracks steps, heart rate and sleep, and its battery lasts up to nine days "
     "on a single charge. It is water resistant to 50 metres, so it can be worn while swimming "
     "but not while scuba diving. Charge it with the magnetic cable for about two hours. If the "
     "screen freezes, restart the tracker by holding the side button for 15 seconds until the "
     "logo appears. Syncing with the PulseFit app happens automatically every hour while "
     "Bluetooth is turned on."),
    ("man-08", "manual", "PulseBand 3 fitness tracker: sleep tracking",
     "The PulseBand 3 detects sleep automatically when you wear it to bed; there is no need to "
     "start a session. In the PulseFit app, each night is broken into light, deep and REM sleep, "
     "and you receive a sleep score from 0 to 100 every morning. For the most accurate "
     "readings, wear the band a finger's width above the wrist bone. The Smart Wake feature "
     "vibrates within a 30-minute window before your alarm time, at the moment you are in your "
     "lightest sleep stage."),
    ("man-09", "manual", "VoltEdge S8 electric scooter: specifications",
     "The VoltEdge S8 electric scooter has a top speed of 25 km/h and a range of up to 40 km on "
     "a full battery, depending on rider weight and terrain. A full charge takes about six "
     "hours with the supplied charger. Keep both pneumatic tyres inflated to 50 psi; "
     "under-inflated tyres reduce range and increase the risk of punctures. The scooter weighs "
     "16 kg and supports riders up to 120 kg. It folds in three seconds using the latch at the "
     "base of the stem."),
    ("man-10", "manual", "VoltEdge S8 electric scooter: troubleshooting",
     "When the VoltEdge S8 detects a fault, it shows a code on the handlebar display and limits "
     "the speed. Error E10 indicates a communication fault between the display and the "
     "controller; check that the stem cable is fully plugged in. Error E21 points to the brake "
     "sensor, which usually needs to be realigned after a fall. Error E30 means the battery "
     "temperature is too high: stop riding and let the scooter cool in the shade. Firmware "
     "updates are installed through the VoltEdge app and can fix many recurring errors."),
    ("man-11", "manual", "ClearAir 300 air purifier",
     "The ClearAir 300 air purifier is designed for rooms of up to 30 square metres and "
     "combines a pre-filter, a true HEPA layer and an activated carbon layer. It has three fan "
     "speeds plus Auto mode, which adjusts the speed according to the built-in particle sensor. "
     "Sleep mode dims all lights and runs the fan at its quietest setting. The filter indicator "
     "turns red after 4,320 hours of operation, roughly six months of continuous use, to show "
     "that the filter should be replaced."),
    ("man-12", "manual", "Orbit smart thermostat: installation",
     "Before installing the Orbit smart thermostat, switch off power to your heating system at "
     "the breaker. The Orbit needs a C-wire for continuous power; if your system does not have "
     "one, use the included power adapter kit. Label each wire with the supplied stickers before "
     "removing your old thermostat. After the first start, the Orbit learns your schedule over "
     "about one week. Its Eco temperature defaults to 18 °C, and geofencing can switch to Eco "
     "mode when every household phone leaves home."),
    # ---------------- recipes ----------------
    ("rec-01", "recipe", "Shakshuka",
     "Shakshuka is a dish of eggs poached in a spiced tomato and pepper sauce. Soften one "
     "chopped onion and two sliced red peppers in olive oil, then add three cloves of garlic, "
     "two teaspoons of smoked paprika and one teaspoon of ground cumin. Pour in two tins of "
     "chopped tomatoes and simmer for ten minutes until thick. Make six small wells in the sauce, "
     "crack an egg into each, cover the pan and cook for about eight minutes, until the whites "
     "are set. Finish with feta and chopped parsley."),
    ("rec-02", "recipe", "Banana bread",
     "This banana bread works best with very ripe, spotty fruit. Mash three ripe bananas and "
     "mix them with 75 g of melted butter, 150 g of brown sugar, one beaten egg and a teaspoon "
     "of vanilla. Stir in 190 g of plain flour, one teaspoon of baking soda and a pinch of salt "
     "until just combined. Pour the batter into a lined loaf tin and bake at 175 °C for about 60 "
     "minutes, until a skewer comes out clean. Let it cool in the tin for ten minutes before "
     "slicing."),
    ("rec-03", "recipe", "Mushroom risotto",
     "A good risotto starts with Arborio rice, which releases starch and gives the dish its "
     "creamy texture. Fry a finely chopped shallot in butter, add 300 g of rice and toast it for "
     "two minutes before pouring in a glass of dry white wine. Add hot vegetable stock one ladle "
     "at a time, stirring often and waiting until each ladle is absorbed. After about 18 "
     "minutes the rice should be tender with a slight bite. Fold in sautéed mushrooms, grated "
     "Parmesan and a knob of cold butter."),
    ("rec-04", "recipe", "Red lentil soup",
     "This simple soup is ready in half an hour. Cook a chopped onion, a carrot and two garlic "
     "cloves in olive oil for five minutes. Add 250 g of red lentils, one teaspoon of ground "
     "cumin, half a teaspoon of turmeric and one litre of vegetable stock. Simmer for 25 minutes, "
     "until the lentils have completely broken down, then blend until smooth. Season with salt "
     "and finish with the juice of half a lemon, which brightens the earthy flavour. Serve with "
     "warm flatbread."),
    ("rec-05", "recipe", "Buttermilk pancakes",
     "For fluffy pancakes, whisk 200 g of flour, two tablespoons of sugar, one teaspoon of "
     "baking powder, half a teaspoon of baking soda and a pinch of salt. In another bowl combine "
     "300 ml of buttermilk, one egg and 30 g of melted butter, then fold the wet ingredients "
     "into the dry ones; a few lumps are fine. Let the batter rest for 10 minutes so the flour "
     "hydrates. Cook ladlefuls on a medium-hot greased pan until bubbles appear on top, then "
     "flip once."),
    ("rec-06", "recipe", "Guacamole",
     "Classic guacamole needs ripe avocados that yield slightly when pressed. Halve three "
     "avocados, scoop the flesh into a bowl and mash it roughly with a fork, leaving some "
     "texture. Stir in the juice of one lime, half a finely chopped red onion, one chopped "
     "tomato, a small handful of cilantro and a little minced jalapeño. Season with salt to "
     "taste. To stop the surface from browning, press cling film directly onto the guacamole "
     "and keep it in the fridge for no more than a day."),
    ("rec-07", "recipe", "Pad Thai",
     "Soak 200 g of flat rice noodles in warm water for 30 minutes until pliable, then drain. "
     "For the sauce, mix three tablespoons of tamarind paste, two tablespoons of fish sauce and "
     "two tablespoons of palm sugar. Stir-fry garlic and prawns or tofu in a very hot wok, push "
     "them aside and scramble two eggs. Add the noodles and sauce and toss for two minutes, then "
     "add bean sprouts and spring onions. Serve topped with crushed roasted peanuts and a wedge "
     "of lime."),
    ("rec-08", "recipe", "Rosemary focaccia",
     "Mix 500 g of strong white flour, 7 g of instant yeast, 10 g of salt and 400 ml of lukewarm "
     "water into a wet, sticky dough. Cover and let it rise for two hours, until doubled. Pour "
     "plenty of olive oil into a baking tray, tip in the dough and stretch it gently to the "
     "corners. Press deep dimples into the surface with your fingertips and scatter over "
     "rosemary needles and flaky sea salt. Bake at 220 °C for 25 minutes, until golden and "
     "crisp underneath."),
    ("rec-09", "recipe", "Chocolate chip cookies",
     "Cream 115 g of soft butter with 100 g of brown sugar and 50 g of white sugar, then beat in "
     "one egg and a teaspoon of vanilla. Add 170 g of flour, half a teaspoon of baking soda and "
     "a pinch of salt, and fold in 150 g of chopped dark chocolate. For the best texture, chill "
     "the dough for 24 hours; resting lets the flour absorb moisture and deepens the toffee "
     "flavour. Bake balls of dough at 180 °C for 11 minutes, until the edges are golden but the "
     "centres are soft."),
    ("rec-10", "recipe", "Tomato sauce with butter and onion",
     "This famously simple sauce comes from the cookbook writer Marcella Hazan. Put one 800 g "
     "tin of whole peeled tomatoes, ideally San Marzano, into a saucepan with 70 g of butter and "
     "one onion peeled and cut in half. Simmer uncovered for 45 minutes, stirring occasionally "
     "and crushing the tomatoes against the side of the pan with a spoon. Remove the onion "
     "before serving and season with salt. The sauce is enough for about 500 g of pasta."),
    ("rec-11", "recipe", "Cold brew coffee",
     "Cold brew is coffee steeped in cold water rather than brewed with hot water, which makes "
     "it smoother and less acidic. Use a coarse grind and a ratio of one part coffee to eight "
     "parts water by weight. Stir to wet all the grounds, cover and leave at room temperature "
     "for 16 hours. Strain through a paper filter or a fine cloth. The concentrate keeps in the "
     "fridge for up to two weeks; dilute it with water or milk before serving over ice."),
    # ---------------- travel ----------------
    ("trv-01", "travel", "Kyoto: Fushimi Inari Shrine",
     "Fushimi Inari Taisha in southern Kyoto is famous for its tunnels of thousands of bright "
     "orange torii gates, each donated by a business or individual. The trail winds up Mount "
     "Inari and takes about two to three hours to complete, although most visitors turn back at "
     "the Yotsutsuji intersection, which offers a view over the city. The shrine is open around "
     "the clock and entry is free. To avoid crowds, arrive before 8 a.m. The shrine is next to "
     "Inari Station on the JR Nara Line."),
    ("trv-02", "travel", "Lisbon: trams and pastries",
     "Lisbon is a city of steep hills, and the vintage yellow Tram 28 is the classic way to see "
     "its historic neighbourhoods, rattling through Graça, Alfama and Baixa. The tram is often "
     "packed, so board early at the Martim Moniz terminus. In the riverside district of Belém, "
     "visitors queue for pastel de nata, the custard tart said to have been created by monks at "
     "the Jerónimos Monastery. The nearby Belém Tower was built in the early sixteenth century "
     "to guard the entrance to the harbour."),
    ("trv-03", "travel", "Iceland: driving the Ring Road",
     "Iceland's Ring Road, officially Route 1, loops around the island for 1,332 km and connects "
     "most of the country's main sights. Driving it comfortably takes at least seven days. "
     "Highlights include the waterfalls Seljalandsfoss and Skógafoss on the south coast, the "
     "Jökulsárlón glacier lagoon and the geothermal area near Lake Mývatn. In winter, some "
     "sections can close because of snow, so check road conditions every morning. Petrol "
     "stations are sparse in the east, so fill up whenever you can."),
    ("trv-04", "travel", "Peru: visiting Machu Picchu",
     "Machu Picchu, the fifteenth-century Inca citadel, sits on a mountain ridge above the "
     "Urubamba River. Entry is limited by daily tickets that are sold for specific time slots and "
     "often sell out weeks ahead in the dry season. Most visitors take the train from Cusco or "
     "Ollantaytambo to the town of Aguas Calientes and then a bus up the mountain. Hikers can "
     "instead walk the classic Inca Trail, a four-day trek that requires a permit and a licensed "
     "guide. The trail closes every February for maintenance."),
    ("trv-05", "travel", "Canada: Banff National Park",
     "Banff is Canada's oldest national park, founded in 1885 in the Rocky Mountains of Alberta. "
     "Every visitor needs a Parks Canada pass, which can be bought online or at the park gates. "
     "Moraine Lake, with its turquoise water and ring of ten peaks, is one of the most "
     "photographed places in the country; private vehicles are no longer allowed on its access "
     "road, so visitors use the Parks Canada shuttle or a commercial bus. The town of Banff is a "
     "90-minute drive west of Calgary."),
    ("trv-06", "travel", "Prague: Old Town highlights",
     "Prague's Old Town Square is home to the astronomical clock, known locally as the Orloj, "
     "which was first installed in 1410 and is the oldest such clock still working. Every hour "
     "between 9 a.m. and 11 p.m., small figures of the apostles appear in the windows above the "
     "dial. From the square, a short walk leads to the Charles Bridge, a stone bridge lined with "
     "thirty statues that crosses the Vltava River to the Lesser Town and the castle district. "
     "Early morning is the quietest time to cross it."),
    ("trv-07", "travel", "Marrakech: the medina and gardens",
     "At the heart of Marrakech's medina lies Jemaa el-Fnaa, a vast square that fills at dusk "
     "with food stalls, musicians and storytellers. Many travellers stay in a riad, a "
     "traditional house built around an inner courtyard. Outside the old walls, the Majorelle "
     "Garden was created by the French painter Jacques Majorelle in the 1920s and later bought "
     "by Yves Saint Laurent; its cobalt-blue villa now houses a Berber museum. Bargaining is "
     "expected in the souks, so start at about half of the asking price."),
    ("trv-08", "travel", "New Zealand: Tongariro Alpine Crossing",
     "The Tongariro Alpine Crossing on New Zealand's North Island is often called the best "
     "one-day hike in the country. The trail is 19.4 km long and crosses a volcanic landscape "
     "past steaming vents and the bright Emerald Lakes. Most walkers need seven to eight hours. "
     "Because the start and end points are far apart, hikers book a shuttle in advance; parking "
     "at the Mangatepopo trailhead is limited to four hours. The weather changes quickly, so "
     "carry warm layers even in summer."),
    ("trv-09", "travel", "Singapore: Gardens by the Bay",
     "Gardens by the Bay is a waterfront park in Singapore known for its Supertrees, vertical "
     "gardens up to 50 metres tall that collect rainwater and generate solar power. Every "
     "evening the free Garden Rhapsody light and sound show takes place among the Supertrees at "
     "7:45 p.m. and 8:45 p.m. The OCBC Skyway, a walkway between two of the trees, costs a small "
     "fee. The two cooled conservatories, the Flower Dome and the Cloud Forest, require a ticket "
     "and are open from 9 a.m. to 9 p.m."),
    ("trv-10", "travel", "Rome: classic sights",
     "Tickets for the Colosseum in Rome are sold for timed entry slots and include the Roman "
     "Forum and the Palatine Hill on the same or the following day. The amphitheatre was "
     "completed in 80 AD under the emperor Titus and could hold around 50,000 spectators. A "
     "short walk away, the Trevi Fountain draws crowds day and night; tradition says that "
     "tossing a coin over your left shoulder guarantees a return to Rome. The coins, worth "
     "thousands of euros a day, are collected and given to charity."),
    ("trv-11", "travel", "Choosing travel insurance",
     "Good travel insurance covers emergency medical treatment, repatriation, trip cancellation "
     "and lost luggage. Check the medical cover limit carefully: for trips to the United States, "
     "many advisers recommend at least $1 million. Most policies exclude pre-existing medical "
     "conditions unless you declare them, and many exclude adventure sports such as skiing "
     "unless you add a winter sports option. Buy the policy as soon as you book, because "
     "cancellation cover only starts from the purchase date. Keep the emergency assistance "
     "number on your phone."),
    # ---------------- science ----------------
    ("sci-01", "science", "The speed of light",
     "Light travels through a vacuum at exactly 299,792,458 metres per second, a value that has "
     "been fixed by definition since 1983, when the metre was redefined in terms of it. Light "
     "from the Sun takes about 8 minutes and 20 seconds to reach Earth. In materials such as "
     "water or glass, light moves more slowly, which is why it bends when it crosses from one "
     "medium into another, an effect called refraction. According to the theory of relativity, "
     "no object with mass can reach the speed of light."),
    ("sci-02", "science", "The structure of DNA",
     "DNA carries genetic instructions in a double helix made of two strands wound around each "
     "other. Each strand is a chain of nucleotides containing one of four bases: adenine, "
     "thymine, guanine and cytosine. Adenine pairs with thymine and guanine pairs with cytosine. "
     "The double-helix model was published in 1953 by James Watson and Francis Crick, who "
     "relied on X-ray diffraction images made by Rosalind Franklin, especially the famous Photo "
     "51. The human genome contains about three billion base pairs."),
    ("sci-03", "science", "Black holes",
     "A black hole is a region of space where gravity is so strong that nothing, not even light, "
     "can escape. Its boundary is called the event horizon. For a non-rotating black hole, the "
     "radius of the event horizon is known as the Schwarzschild radius, after the physicist Karl "
     "Schwarzschild, who found the solution in 1916. In 2019 the Event Horizon Telescope "
     "released the first image of a black hole, the giant one at the centre of the galaxy M87, "
     "about 55 million light-years away."),
    ("sci-04", "science", "Tardigrades",
     "Tardigrades, also called water bears, are microscopic animals about half a millimetre "
     "long with eight stubby legs. They live in moss, soil and oceans all over the world. When "
     "their surroundings dry out, they can enter a state called cryptobiosis, curling into a "
     "dehydrated ball known as a tun and slowing their metabolism to almost nothing. In this "
     "state they survive extreme cold, high radiation and even the vacuum of space, as an "
     "experiment on a European satellite showed in 2007."),
    ("sci-05", "science", "Plate tectonics",
     "The theory of plate tectonics explains that Earth's outer shell is broken into large "
     "plates that move a few centimetres each year. In 1912 the German scientist Alfred Wegener "
     "proposed continental drift, arguing that the continents had once formed a single "
     "supercontinent he called Pangaea. His idea was rejected for decades because he could not "
     "explain what moved the continents. Evidence from seafloor spreading in the 1960s finally "
     "provided the mechanism, and the theory became the foundation of modern geology."),
    ("sci-06", "science", "How mRNA vaccines work",
     "An mRNA vaccine gives the body's cells temporary instructions to make a harmless piece of "
     "a virus, usually a surface protein. The immune system recognises this protein as foreign "
     "and builds antibodies and memory cells against it. The mRNA is wrapped in tiny fat "
     "droplets called lipid nanoparticles, which protect it and help it enter cells. The mRNA "
     "never enters the cell nucleus and is broken down within days. Katalin Karikó and Drew "
     "Weissman received the 2023 Nobel Prize in Physiology or Medicine for work that made these "
     "vaccines possible."),
    ("sci-07", "science", "Boiling point and altitude",
     "At sea level, pure water boils at 100 °C because that is the temperature at which its "
     "vapour pressure equals the air pressure of about 101 kilopascals. Higher up, the air "
     "pressure is lower, so water boils at a lower temperature. In Denver, about 1,600 metres "
     "above sea level, water boils at roughly 95 °C, and near the summit of Mount Everest it "
     "boils at about 70 °C. This is why pasta and beans take longer to cook at altitude, and why "
     "pressure cookers are popular in mountain regions."),
    ("sci-08", "science", "The octopus",
     "Octopuses are among the most intelligent invertebrates. An octopus has three hearts: two "
     "pump blood through the gills, and the third pumps it around the rest of the body. Their "
     "blood is blue because it uses a copper-based protein called hemocyanin to carry oxygen. "
     "About two-thirds of an octopus's neurons are located in its eight arms rather than in its "
     "brain, which lets each arm react to its surroundings on its own. Many species can change "
     "colour and texture in a fraction of a second."),
    ("sci-09", "science", "The discovery of penicillin",
     "In September 1928, the Scottish bacteriologist Alexander Fleming returned from holiday to "
     "his laboratory at St Mary's Hospital in London and noticed that a mould had contaminated "
     "one of his dishes of Staphylococcus bacteria. Around the mould, the bacteria had been "
     "killed. The mould was Penicillium notatum, and Fleming named the active substance "
     "penicillin. It was not until the early 1940s that Howard Florey and Ernst Chain found a "
     "way to purify it in quantity, and the three men shared the Nobel Prize in 1945."),
    ("sci-10", "science", "Why the oceans have tides",
     "Tides are caused mainly by the gravitational pull of the Moon, with a smaller contribution "
     "from the Sun. The Moon pulls the ocean on the near side of Earth towards it, and a second "
     "bulge forms on the far side, so most coasts see two high tides and two low tides roughly "
     "every 24 hours and 50 minutes. When the Sun, Moon and Earth line up at new and full moon, "
     "their effects combine to produce larger spring tides. The Bay of Fundy in Canada has the "
     "highest tidal range in the world, up to 16 metres."),
    ("sci-11", "science", "The periodic table",
     "The Russian chemist Dmitri Mendeleev published his periodic table in 1869, arranging the "
     "known elements by atomic weight and grouping those with similar properties. His boldest "
     "move was to leave gaps for elements that had not yet been discovered and to predict their "
     "properties; gallium and germanium were found soon afterwards and matched his predictions. "
     "Today the table is ordered by atomic number, the number of protons in the nucleus, and it "
     "contains 118 confirmed elements."),
    # ---------------- history ----------------
    ("his-01", "history", "Gutenberg and the printing press",
     "Around 1440, the goldsmith Johannes Gutenberg developed a printing press with movable "
     "metal type in the German city of Mainz. His system combined durable type cast from a lead "
     "alloy, an oil-based ink and a press adapted from those used for wine. The most famous "
     "product of his workshop is the Gutenberg Bible, completed around 1455, of which about 180 "
     "copies were printed. Within fifty years, printing presses had spread to more than 200 "
     "European cities, making books far cheaper."),
    ("his-02", "history", "Magna Carta",
     "Magna Carta, Latin for Great Charter, was agreed by King John of England at Runnymede, "
     "near Windsor, on 15 June 1215. It was a peace treaty between the unpopular king and a "
     "group of rebel barons, and it promised protection of church rights, limits on feudal "
     "payments and swift justice. The Pope annulled it within weeks, but it was reissued several "
     "times. Its clause that no free man may be imprisoned except by the lawful judgement of "
     "his peers later inspired constitutional documents around the world."),
    ("his-03", "history", "The fall of the Berlin Wall",
     "The Berlin Wall divided East and West Berlin from 1961 until the night of 9 November 1989, "
     "when an East German spokesman, Günter Schabowski, mistakenly announced at a press "
     "conference that new travel rules took effect immediately. Thousands of East Berliners "
     "gathered at the checkpoints, and the guards at Bornholmer Straße were the first to open "
     "the gates. Crowds began chipping pieces off the wall that same night. Germany was formally "
     "reunified less than a year later, on 3 October 1990."),
    ("his-04", "history", "Apollo 11",
     "Apollo 11 launched from Kennedy Space Center on 16 July 1969. Four days later, on 20 July, "
     "the lunar module Eagle landed in the Sea of Tranquillity with Neil Armstrong and Buzz "
     "Aldrin on board, while Michael Collins remained in lunar orbit aboard the command module "
     "Columbia. Armstrong became the first person to walk on the Moon, followed by Aldrin about "
     "twenty minutes later. The astronauts collected 21.5 kg of lunar samples and returned "
     "safely with a splashdown in the Pacific Ocean on 24 July."),
    ("his-05", "history", "The Silk Road",
     "The Silk Road was not a single road but a network of trade routes linking China with "
     "Central Asia, Persia, the Middle East and the Mediterranean. It flourished from the Han "
     "dynasty in the second century BC, when the envoy Zhang Qian travelled west, until about the "
     "fifteenth century. Silk, paper and porcelain moved west, while horses, glassware and silver "
     "moved east. Ideas travelled too: Buddhism spread from India to China along these routes. "
     "The German geographer Ferdinand von Richthofen coined the name in 1877."),
    ("his-06", "history", "The Rosetta Stone",
     "The Rosetta Stone is a granodiorite slab carrying the same decree from 196 BC in three "
     "scripts: Egyptian hieroglyphs, Demotic and ancient Greek. French soldiers found it in 1799 "
     "near the town of Rashid, known to Europeans as Rosetta, during Napoleon's campaign in "
     "Egypt. Because scholars could read the Greek text, the stone became the key to "
     "understanding hieroglyphs. The French scholar Jean-François Champollion announced his "
     "decipherment in 1822. The stone has been displayed in the British Museum since 1802."),
    ("his-07", "history", "Women's suffrage in New Zealand",
     "In 1893 New Zealand became the first self-governing country in the world to give all "
     "adult women the right to vote in parliamentary elections. The campaign was led by Kate "
     "Sheppard, whose petitions gathered nearly 32,000 signatures, at the time almost a quarter "
     "of the adult female population. The Electoral Act was signed on 19 September 1893, and "
     "women voted for the first time in the general election ten weeks later. Women could not "
     "stand for parliament until 1919."),
    ("his-08", "history", "The Panama Canal",
     "The Panama Canal connects the Atlantic and Pacific Oceans across the Isthmus of Panama, "
     "sparing ships the long voyage around South America. A French attempt in the 1880s, led by "
     "Ferdinand de Lesseps, failed because of disease and engineering problems. The United "
     "States took over the project in 1904 and opened the canal on 15 August 1914. Ships are "
     "raised and lowered about 26 metres by a system of locks. Control of the canal passed to "
     "Panama at the end of 1999."),
    ("his-09", "history", "The Library of Alexandria",
     "The Library of Alexandria in Egypt was one of the largest libraries of the ancient world, "
     "founded in the early third century BC under the Ptolemaic dynasty. Scholars there edited "
     "Homer's poems, and the astronomer Eratosthenes, who served as chief librarian, estimated "
     "the circumference of the Earth with remarkable accuracy. Contrary to the popular story, "
     "the library was not destroyed in a single fire; it declined gradually over several "
     "centuries through funding cuts, political purges and war."),
    ("his-10", "history", "The fall of Constantinople",
     "Constantinople, the capital of the Byzantine Empire, fell to the Ottoman army of Sultan "
     "Mehmed II on 29 May 1453 after a siege of about 53 days. The Ottomans used enormous "
     "cannons to batter the city's famous land walls, and they moved ships overland on greased "
     "logs to reach the Golden Horn. The last Byzantine emperor, Constantine XI, died in the "
     "fighting. Mehmed made the city his new capital, and the Hagia Sophia was converted into a "
     "mosque."),
    ("his-11", "history", "The Terracotta Army",
     "In March 1974, farmers digging a well near Lintong, outside the city of Xi'an in China, "
     "found fragments of clay figures. They had uncovered the Terracotta Army, thousands of "
     "life-sized soldiers buried around 210 BC to guard the tomb of Qin Shi Huang, the first "
     "emperor of a unified China. Each soldier has individual facial features, and the figures "
     "were originally painted in bright colours. Archaeologists estimate the pits contain about "
     "8,000 soldiers, along with horses and chariots."),
    # ---------------- IT how-tos ----------------
    ("it-01", "it", "Flush the DNS cache on Windows",
     "If websites fail to load after a network change, a stale DNS cache may be the cause. On "
     "Windows, open the Start menu, type cmd, right-click Command Prompt and choose Run as "
     "administrator. Then type ipconfig /flushdns and press Enter. You should see the message "
     "Successfully flushed the DNS Resolver Cache. To view the current cache instead, use "
     "ipconfig /displaydns. On macOS the equivalent is running sudo dscacheutil -flushcache "
     "followed by restarting the mDNSResponder process."),
    ("it-02", "it", "Create an SSH key",
     "SSH keys let you log in to servers and code hosts without typing a password. To create a "
     "modern key, open a terminal and run ssh-keygen -t ed25519 -C followed by a label such as "
     "your work email. Accept the default location, which is the .ssh folder in your home "
     "directory, and choose a strong passphrase. Two files are created: the private key "
     "id_ed25519, which must never be shared, and the public key id_ed25519.pub, which you copy "
     "to the server or paste into your account settings."),
    ("it-03", "it", "Undo the last Git commit",
     "If you committed too early in Git, you can undo the last commit while keeping your "
     "changes. Run git reset --soft HEAD~1 to move the branch back by one commit and leave the "
     "changes staged. Use git reset --mixed HEAD~1 if you want the changes unstaged instead. Only "
     "use git reset --hard HEAD~1 if you want to throw the changes away completely. If the "
     "commit has already been pushed to a shared branch, prefer git revert, which creates a new "
     "commit that reverses the old one without rewriting history."),
    ("it-04", "it", "Find large files on Linux",
     "When a Linux disk fills up, start by checking overall usage with df -h, which lists each "
     "mounted file system with its size and free space. To see which folders are largest, go to "
     "the directory and run du -sh * | sort -h, which prints the size of each item in human "
     "readable form, sorted from smallest to largest. To find individual files bigger than one "
     "gigabyte anywhere under your home directory, use find ~ -type f -size +1G. Old logs in "
     "/var/log are a common culprit."),
    ("it-05", "it", "Turn on BitLocker in Windows",
     "BitLocker encrypts the whole system drive so that data stays protected if a laptop is "
     "lost or stolen. It is available in the Pro, Enterprise and Education editions of Windows. "
     "Open Control Panel, go to System and Security and choose BitLocker Drive Encryption, then "
     "select Turn on BitLocker next to the system drive. Windows asks where to save the 48-digit "
     "recovery key; store it somewhere safe and separate from the laptop. Encryption runs in "
     "the background, and you can keep working while it finishes."),
    ("it-06", "it", "Take screenshots on a Mac",
     "macOS has built-in keyboard shortcuts for screenshots. Press Shift, Command and 3 together "
     "to capture the entire screen. Press Shift, Command and 4 to turn the pointer into "
     "crosshairs and drag to select an area; press the Space bar afterwards to capture a single "
     "window instead. Shift, Command and 5 opens a toolbar with options for screen recording and "
     "a timer. By default screenshots are saved to the desktop as PNG files with the date and "
     "time in the name."),
    ("it-07", "it", "Create a Python virtual environment",
     "A virtual environment keeps the packages of one Python project separate from those of "
     "others. In the project folder, run python -m venv .venv to create an environment in a "
     "hidden folder called .venv. Activate it with source .venv/bin/activate on macOS and Linux, "
     "or with .venv\\Scripts\\activate on Windows; the prompt then shows the environment's name. "
     "Install packages with pip as usual and record them with pip freeze > requirements.txt. Run "
     "deactivate to leave the environment."),
    ("it-08", "it", "Check a hard drive's health",
     "Most modern drives report their own health through a system called S.M.A.R.T. On Linux, "
     "install the smartmontools package and run sudo smartctl -H /dev/sda to see an overall "
     "assessment, or smartctl -a for every attribute. Watch the reallocated sector count and the "
     "pending sector count: rising values are an early warning that the drive is failing. You "
     "can start a self-test with smartctl -t short, which takes about two minutes. Always keep a "
     "current backup before a drive shows symptoms."),
    ("it-09", "it", "Reset a home router",
     "Restarting a router simply means unplugging it for 30 seconds, but a factory reset erases "
     "all of its settings, including the Wi-Fi name and password. To perform a factory reset, "
     "find the small recessed Reset button on the back and hold it with a paperclip for about 10 "
     "seconds while the router is switched on, until the lights flash. After it restarts, "
     "connect using the default network name and password printed on the label underneath, then "
     "change the admin password straight away."),
    ("it-10", "it", "Clean up Docker disk space",
     "Docker images, stopped containers and build caches can quietly use many gigabytes. Run "
     "docker system df to see how much space each type uses. To remove images that no container "
     "uses, run docker image prune -a; without the -a flag only dangling images are deleted. "
     "docker container prune removes stopped containers, and docker builder prune clears the "
     "build cache. The broadest command, docker system prune, removes all of these at once, but "
     "it does not remove volumes unless you add the --volumes flag."),
    ("it-11", "it", "Clear the browser cache in Chrome",
     "Clearing the cache can fix pages that look broken or out of date. In Google Chrome on "
     "Windows or Linux, press Ctrl+Shift+Delete to open the Clear browsing data dialog; on a Mac "
     "the shortcut is Command+Shift+Delete. Choose a time range, tick Cached images and files and "
     "untick anything you want to keep, such as passwords. Then click Delete data. To reload a "
     "single page without its cached copy, press Ctrl+Shift+R, which performs a hard reload."),
]

# (query id, gold doc id, query, answers that appear verbatim in the gold doc)
QUERIES = [
    ("q01", "pol-01", "What are the core hours at Larkspur Analytics?", ["10:00 to 15:00"]),
    ("q02", "pol-01", "Through which portal do Larkspur employees register their remote days?", ["HubDesk"]),
    ("q03", "pol-02", "What is the daily meal cap when travelling for Larkspur Analytics?", ["$65"]),
    ("q04", "pol-02", "Who must also sign off on a Larkspur expense above $500?", ["finance director"]),
    ("q05", "pol-03", "How many weeks of paid parental leave does the primary caregiver get at Larkspur Analytics?", ["18 weeks"]),
    ("q06", "pol-04", "What is the standard hotel cap per night under the Larkspur travel policy?", ["$220"]),
    ("q07", "pol-05", "What is the minimum password length at Larkspur Analytics?", ["14 characters"]),
    ("q08", "pol-05", "What is the name of Larkspur's approved password manager?", ["Keystone Vault"]),
    ("q09", "pol-06", "Within how many days can unopened items be returned to Brightwater Foods?", ["45 days"]),
    ("q10", "pol-07", "Above what order value is standard shipping free at Brightwater Foods?", ["$49"]),
    ("q11", "pol-08", "How long do Harvest Points last before they expire?", ["18 months"]),
    ("q12", "pol-09", "What prefix do Corvane Logistics claim reference numbers start with?", ["CLM"]),
    ("q13", "pol-10", "How long must a Corvane driver's break be after four and a half hours of driving?", ["45 minutes"]),
    ("q14", "pol-11", "What is the name of the first-week orientation programme at Larkspur Analytics?", ["Launchpad"]),
    ("q15", "pol-12", "By what date must carried-over Larkspur leave days be taken?", ["31 March"]),
    ("q16", "man-01", "How often should the AeroBrew X2 be descaled?", ["every 60 days"]),
    ("q17", "man-02", "What is the capacity of the AeroBrew X2 water tank?", ["1.8-litre"]),
    ("q18", "man-03", "What does error E7 mean on the AeroBrew X2?", ["overheating"]),
    ("q19", "man-04", "How long do you hold the Home and Spot buttons to reset the Nimbus R5 Wi-Fi?", ["eight seconds"]),
    ("q20", "man-05", "How often should the HEPA filter of the Nimbus R5 be replaced?", ["every three months"]),
    ("q21", "man-06", "What is the packed weight of the TrailLite 40 tent?", ["2.1 kg"]),
    ("q22", "man-07", "To what depth is the PulseBand 3 water resistant?", ["50 metres"]),
    ("q23", "man-09", "What tyre pressure is recommended for the VoltEdge S8?", ["50 psi"]),
    ("q24", "man-10", "Which VoltEdge S8 error code points to the brake sensor?", ["E21"]),
    ("q25", "man-11", "After how many hours of operation does the ClearAir 300 filter indicator turn red?", ["4,320"]),
    ("q26", "man-12", "What is the default Eco temperature of the Orbit thermostat?", ["18 °C"]),
    ("q27", "rec-01", "How many eggs go into the shakshuka recipe?", ["six"]),
    ("q28", "rec-02", "At what temperature is the banana bread baked?", ["175 °C"]),
    ("q29", "rec-03", "Which type of rice is used for the mushroom risotto?", ["Arborio"]),
    ("q30", "rec-07", "How long should the rice noodles soak for the Pad Thai?", ["30 minutes"]),
    ("q31", "rec-08", "How long should the focaccia dough rise?", ["two hours"]),
    ("q32", "rec-09", "How long should the chocolate chip cookie dough be chilled?", ["24 hours"]),
    ("q33", "rec-10", "Which cookbook writer is the butter and onion tomato sauce associated with?", ["Marcella Hazan"]),
    ("q34", "rec-11", "What coffee-to-water ratio does the cold brew recipe use?", ["one part coffee to eight parts water"]),
    ("q35", "trv-01", "Which railway line serves Inari Station near Fushimi Inari Taisha?", ["JR Nara Line"]),
    ("q36", "trv-02", "Which tram is the classic way to see Lisbon's historic neighbourhoods?", ["Tram 28"]),
    ("q37", "trv-03", "How long is Iceland's Ring Road?", ["1,332 km"]),
    ("q38", "trv-04", "In which month does the Inca Trail close for maintenance?", ["February"]),
    ("q39", "trv-06", "In what year was Prague's astronomical clock first installed?", ["1410"]),
    ("q40", "trv-07", "Which painter created the Majorelle Garden in Marrakech?", ["Jacques Majorelle"]),
    ("q41", "trv-08", "How long is the Tongariro Alpine Crossing?", ["19.4 km"]),
    ("q42", "trv-09", "What time is the first Garden Rhapsody show at Gardens by the Bay?", ["7:45 p.m."]),
    ("q43", "sci-01", "How long does light from the Sun take to reach Earth?", ["8 minutes and 20 seconds"]),
    ("q44", "sci-02", "Whose X-ray image known as Photo 51 helped reveal the structure of DNA?", ["Rosalind Franklin"]),
    ("q45", "sci-03", "Which galaxy contained the first black hole ever imaged?", ["M87"]),
    ("q46", "sci-04", "What is the dehydrated ball a tardigrade curls into called?", ["a tun"]),
    ("q47", "sci-05", "What name did Alfred Wegener give to the supercontinent?", ["Pangaea"]),
    ("q48", "sci-07", "At roughly what temperature does water boil in Denver?", ["95 °C"]),
    ("q49", "sci-08", "How many hearts does an octopus have?", ["three hearts"]),
    ("q50", "sci-09", "In what year did Alexander Fleming discover penicillin?", ["1928"]),
    ("q51", "sci-11", "In what year did Mendeleev publish his periodic table?", ["1869"]),
    ("q52", "his-01", "In which city did Gutenberg develop his printing press?", ["Mainz"]),
    ("q53", "his-02", "Where did King John agree to Magna Carta?", ["Runnymede"]),
    ("q54", "his-04", "Which Apollo 11 astronaut stayed in lunar orbit?", ["Michael Collins"]),
    ("q55", "his-06", "Who deciphered the hieroglyphs of the Rosetta Stone?", ["Champollion"]),
    ("q56", "his-07", "Who led the campaign for women's suffrage in New Zealand?", ["Kate Sheppard"]),
    ("q57", "his-08", "On what date did the Panama Canal open?", ["15 August 1914"]),
    ("q58", "it-01", "Which command flushes the DNS cache on Windows?", ["ipconfig /flushdns"]),
    ("q59", "it-03", "Which Git command undoes the last commit but keeps the changes staged?", ["git reset --soft HEAD~1"]),
    ("q60", "it-10", "Which command removes all Docker images not used by any container?", ["docker image prune -a"]),
]


def main():
    ids = [d[0] for d in DOCS]
    assert len(ids) == len(set(ids)), "duplicate doc id"
    by_id = {d[0]: d for d in DOCS}
    errors = []
    for did, _cat, _title, text in DOCS:
        n = len(text.split())
        if not 60 <= n <= 150:
            errors.append(f"{did}: {n} words")
    qids = [q[0] for q in QUERIES]
    assert len(qids) == len(set(qids)), "duplicate query id"
    for qid, gold, _q, answers in QUERIES:
        if gold not in by_id:
            errors.append(f"{qid}: unknown gold {gold}")
            continue
        for a in answers:
            if a not in by_id[gold][3]:
                errors.append(f"{qid}: answer {a!r} not verbatim in {gold}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        sys.exit(1)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "docs.jsonl", "w", encoding="utf-8") as f:
        for did, cat, title, text in DOCS:
            f.write(json.dumps({"id": did, "category": cat, "title": title, "text": text},
                               ensure_ascii=False) + "\n")
    with open(OUT / "queries.jsonl", "w", encoding="utf-8") as f:
        for qid, gold, q, answers in QUERIES:
            f.write(json.dumps({"id": qid, "gold_doc": gold, "query": q, "answers": answers},
                               ensure_ascii=False) + "\n")
    print(f"wrote {len(DOCS)} docs and {len(QUERIES)} queries to {OUT}")


if __name__ == "__main__":
    main()
