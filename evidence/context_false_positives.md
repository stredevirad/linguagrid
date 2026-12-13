# Context precision: sentences where no rule may fire

`scripts/context_false_positives.py` on `eval/context_false_positives.jsonl`: 102 items, **0 false fires**. Real IndicTrans2 200M, uncached; each item uses the technical domain whose rules could misfire.

| id | domain | source | output | fired |
|---|---|---|---|---|
| fp-en-ml-01 | solar | The voltage range is 200 to 800 V. | വോൾട്ടേജ് പരിധി 200 മുതൽ 800 V വരെയാണ്. | - |
| fp-en-hi-01 | solar | The voltage range is 200 to 800 V. | वोल्टेज सीमा 200 से 800 V तक है। | - |
| fp-en-ml-02 | billing | Choose a price range for the quote. | ഉദ്ധരണിക്കായി ഒരു വില പരിധി തിരഞ്ഞെടുക്കുക. | - |
| fp-en-hi-02 | billing | Choose a price range for the quote. | उद्धरण के लिए एक मूल्य सीमा चुनें। | - |
| fp-en-ml-03 | solar | The roof area is 50 square meters. | മേൽക്കൂരയുടെ വിസ്തീർണ്ണം 50 ചതുരശ്ര മീറ്ററാണ്. | - |
| fp-en-hi-03 | solar | The roof area is 50 square meters. | छत का क्षेत्रफल 50 वर्ग मीटर है। | - |
| fp-en-ml-04 | solar | We planned a trip to Munnar next week. | അടുത്തയാഴ്ച മൂന്നാറിലേക്ക് ഒരു യാത്ര പ്ലാൻ ചെയ്തു. | - |
| fp-en-hi-04 | solar | We planned a trip to Munnar next week. | हमने अगले सप्ताह मुन्नार की यात्रा की योजना बनाई। | - |
| fp-en-ml-05 | solar | Load the truck before noon. | ഉച്ചകഴിഞ്ഞ് മുമ്പ് ട്രക്ക് ലോഡ് ചെയ്യുക. | - |
| fp-en-hi-05 | solar | Load the truck before noon. | दोपहर से पहले ट्रक को लोड कर लें। | - |
| fp-en-ml-06 | solar | Hang a string of lights on the gate. | ഗേറ്റിൽ ഒരു ലൈറ്റ് സ്ട്രിംഗ് തൂക്കിയിടുക. | - |
| fp-en-hi-06 | solar | Hang a string of lights on the gate. | गेट पर रोशनी की एक डोर लटकाएं। | - |
| fp-en-ml-07 | battery_management | Send the photo from your cell phone. | നിങ്ങളുടെ സെൽ ഫോണിൽ നിന്ന് ഫോട്ടോ അയയ്ക്കുക. | - |
| fp-en-hi-07 | battery_management | Send the photo from your cell phone. | अपने सेल फोन से फोटो भेजें। | - |
| fp-en-ml-08 | solar | The office is on the ground floor. | താഴത്തെ നിലയിലാണ് ഓഫീസ്. | - |
| fp-en-hi-08 | solar | The office is on the ground floor. | कार्यालय भूतल पर है। | - |
| fp-en-ml-09 | solar | The panel discussion starts at 10 AM. | രാവിലെ 10 മണിക്ക് പാനൽ ചർച്ച ആരംഭിക്കുന്നു. | - |
| fp-en-hi-09 | solar | The panel discussion starts at 10 AM. | पैनल चर्चा सुबह 10 बजे शुरू होती है। | - |
| fp-en-ml-10 | billing | The restaurant added a service charge. | റെസ്റ്റോറൻറ് ഒരു സർവീസ് ചാർജ് കൂടി ചേർത്തു. | - |
| fp-en-hi-10 | billing | The restaurant added a service charge. | रेस्तरां ने एक सेवा शुल्क जोड़ा। | - |
| fp-en-ml-11 | service | I bought a bus ticket to Kochi. | ഞാൻ കൊച്ചിയിലേക്കുള്ള ഒരു ബസ് ടിക്കറ്റ് വാങ്ങി. | - |
| fp-en-hi-11 | service | I bought a bus ticket to Kochi. | मैंने कोच्चि के लिए बस का टिकट खरीदा। | - |
| fp-en-ml-12 | billing | Your electricity bill is ready and the meter reading is 4520. | നിങ്ങളുടെ വൈദ്യുതി ബിൽ തയ്യാറായിക്കഴിഞ്ഞു, മീറ്റർ റീഡിംഗ് 4520 ആണ്. | - |
| fp-en-hi-12 | billing | Your electricity bill is ready and the meter reading is 4520. | आपका बिजली का बिल तैयार है और मीटर रीडिंग 4520 है। | - |
| fp-en-ml-13 | solar | The plant in my garden needs water. | എൻറെ തോട്ടത്തിലെ ചെടിക്ക് വെള്ളം വേണം. | - |
| fp-en-hi-13 | solar | The plant in my garden needs water. | मेरे बगीचे के पौधे को पानी की जरूरत है। | - |
| fp-en-ml-14 | solar | He tripped over the cable near the inverter. | ഇൻവെർട്ടറിന് സമീപമുള്ള കേബിളിന് മുകളിലൂടെ അയാൾ തെറിച്ചു വീണു. | - |
| fp-en-hi-14 | solar | He tripped over the cable near the inverter. | वह इन्वर्टर के पास केबल के ऊपर से फिसल गया। | - |
| fp-en-ml-15 | solar | The fault was mine, not the installer's. | തെറ്റ് ഇൻസ്റ്റാളറിൻ്റെതായിരുന്നില്ല, എന്റെതായിരുന്നു. | - |
| fp-en-hi-15 | solar | The fault was mine, not the installer's. | गलती इंस्टॉलर की नहीं बल्कि माइन की थी। | - |
| fp-en-ml-16 | solar | This array of options is confusing. | ഈ ഓപ്ഷനുകളുടെ നിര ആശയക്കുഴപ്പമുണ്ടാക്കുന്നു. | - |
| fp-en-hi-16 | solar | This array of options is confusing. | विकल्पों की यह सरणी भ्रमित करने वाली है। | - |
| fp-en-ml-17 | solar | Earth is the third planet from the sun. | സൂര്യനിൽ നിന്ന് മൂന്നാമത്തെ ഗ്രഹമാണ് ഭൂമി. | - |
| fp-en-hi-17 | solar | Earth is the third planet from the sun. | पृथ्वी सूर्य से तीसरा ग्रह है। | - |
| fp-en-ml-18 | solar | The service at the hotel was slow. | ഹോട്ടലിലെ സർവീസ് മന്ദഗതിയിലായിരുന്നു. | - |
| fp-en-hi-18 | solar | The service at the hotel was slow. | होटल में सेवा धीमी थी। | - |
| fp-en-ml-19 | battery_management | The discharge from the hospital was on Monday. | തിങ്കളാഴ്ചയാണ് ആശുപത്രിയിൽ നിന്ന് ഡിസ്ചാർജ് ചെയ്തത്. | - |
| fp-en-hi-19 | battery_management | The discharge from the hospital was on Monday. | सोमवार को अस्पताल से छुट्टी दी गई थी। | - |
| fp-en-ml-20 | solar | Check the capacity of the hall before the meeting. | യോഗത്തിന് മുമ്പ് ഹാളിൻറെ ശേഷി പരിശോധിക്കുക. | - |
| fp-en-hi-20 | solar | Check the capacity of the hall before the meeting. | बैठक से पहले हॉल की क्षमता की जांच करें। | - |
| fp-en-ml-21 | billing | Credit card payments are accepted. | ക്രെഡിറ്റ് കാർഡ് പേയ്മെന്റുകൾ സ്വീകരിക്കപ്പെടുന്നു. | - |
| fp-en-hi-21 | billing | Credit card payments are accepted. | क्रेडिट कार्ड भुगतान स्वीकार किए जाते हैं। | - |
| fp-en-ml-22 | billing | The bill of the bird is yellow. | പക്ഷിയുടെ നോട്ട് മഞ്ഞയാണ്. | - |
| fp-en-hi-22 | billing | The bill of the bird is yellow. | पक्षी का बिल पीला होता है। | - |
| fp-en-ml-23 | service | Close the ticket counter at 6 PM. | വൈകുന്നേരം 6 മണിക്ക് ടിക്കറ്റ് കൌണ്ടർ അടയ്ക്കുക. | - |
| fp-en-hi-23 | service | Close the ticket counter at 6 PM. | शाम 6 बजे टिकट काउंटर बंद कर दें। | - |
| fp-en-ml-24 | solar | He is a record breaker in athletics. | അത്ലറ്റിക്സിൽ റെക്കോർഡ് തകർത്ത താരമാണ് അദ്ദേഹം. | - |
| fp-en-hi-24 | solar | He is a record breaker in athletics. | वह एथलेटिक्स में एक रिकॉर्ड तोड़ने वाले हैं। | - |
| fp-en-ml-25 | solar | The panel of judges will decide. | ജഡ്ജിമാരുടെ പാനൽ തീരുമാനിക്കും. | - |
| fp-en-hi-25 | solar | The panel of judges will decide. | न्यायाधीशों का पैनल फैसला करेगा। | - |
| fp-en-ml-26 | solar | The load of laundry is ready. | അലക്കൽ ലോഡ് തയ്യാറായി. | - |
| fp-en-hi-26 | solar | The load of laundry is ready. | कपड़े धोने का भार तैयार है। | - |
| fp-en-ml-27 | solar | Save the file before the trip. | യാത്രയ്ക്ക് മുമ്പ് ഫയൽ സേവ് ചെയ്യുക. | - |
| fp-en-hi-27 | solar | Save the file before the trip. | यात्रा से पहले फ़ाइल को सहेजें। | - |
| fp-en-ml-28 | solar | The next generation of farmers uses phones. | അടുത്ത തലമുറയിലെ കർഷകർ ഫോണുകൾ ഉപയോഗിക്കുന്നു. | - |
| fp-en-hi-28 | solar | The next generation of farmers uses phones. | किसानों की अगली पीढ़ी फोन का उपयोग करती है। | - |
| fp-en-ml-29 | solar | The patient needs a heart operation. | രോഗിക്ക് ഹൃദയ ശസ്ത്രക്രിയ ആവശ്യമാണ്. | - |
| fp-en-hi-29 | solar | The patient needs a heart operation. | रोगी को हृदय के ऑपरेशन की आवश्यकता होती है। | - |
| fp-en-ml-30 | service | A train ticket costs ₹450. | ഒരു ട്രെയിൻ ടിക്കറ്റിന് ₹450 ആണ് വില. | - |
| fp-en-hi-30 | service | A train ticket costs ₹450. | एक ट्रेन टिकट की कीमत ₹450 है। | - |
| fp-en-ml-31 | solar | The ice breaker game was fun. | ഐസ് ബ്രേക്കർ ഗെയിം രസകരമായിരുന്നു. | - |
| fp-en-hi-31 | solar | The ice breaker game was fun. | आइस ब्रेकर गेम मजेदार था। | - |
| fp-en-ml-32 | billing | Keep the receipt after paying the bill at the restaurant. | ബിൽ അടച്ച ശേഷം രസീത് റെസ്റ്റോറന്റിൽ സൂക്ഷിക്കുക. | - |
| fp-en-hi-32 | billing | Keep the receipt after paying the bill at the restaurant. | बिल का भुगतान करने के बाद रसीद को रेस्तरां में रखें। | - |
| fp-en-ml-33 | battery_management | The cell membrane protects the cell contents. | സെൽ മെംബ്രൻ സെല്ലിൻ്റെ ഉള്ളടക്കത്തെ സംരക്ഷിക്കുന്നു. | - |
| fp-en-hi-33 | battery_management | The cell membrane protects the cell contents. | कोशिका झिल्ली कोशिका सामग्री की रक्षा करती है। | - |
| fp-en-ml-34 | battery_management | Charge your phone before the trip. | യാത്രയ്ക്ക് മുമ്പ് നിങ്ങളുടെ ഫോൺ ചാർജ് ചെയ്യുക. | - |
| fp-en-hi-34 | battery_management | Charge your phone before the trip. | यात्रा से पहले अपने फोन को चार्ज करें। | - |
| fp-en-ml-35 | battery_management | The doctor will discharge her tomorrow. | ഡോക്ടർ നാളെ അവളെ ഡിസ്ചാർജ് ചെയ്യും. | - |
| fp-en-hi-35 | battery_management | The doctor will discharge her tomorrow. | डॉक्टर कल उसे छुट्टी दे देंगे। | - |
| fp-en-ml-36 | battery_management | The prisoner was moved to a jail cell. | തടവുകാരനെ ഒരു ജയിൽ സെല്ലിലേക്ക് മാറ്റി. | - |
| fp-en-hi-36 | battery_management | The prisoner was moved to a jail cell. | कैदी को जेल की कोठरी में ले जाया गया। | - |
| fp-ml-en-01 | solar | മൂന്നാറിലേക്ക് ഒരു ട്രിപ്പ് പോയി. | A trip to Munnar was gone. | - |
| fp-ml-en-02 | solar | ഗേറ്റിൽ ഒരു സ്ട്രിങ് ലൈറ്റ് തൂക്കുക. | Hang a string light at the gate. | - |
| fp-ml-en-03 | battery_management | സെൽ ഫോണിൽ നിന്ന് ഫോട്ടോ അയയ്ക്കുക. | Send the photo from the cell phone. | - |
| fp-ml-en-04 | solar | ഓഫീസ് ഗ്രൗണ്ട് ഫ്ലോറിലാണ്. | The office is on the ground floor. | - |
| fp-ml-en-05 | solar | പാനൽ ചർച്ച പത്ത് മണിക്ക് തുടങ്ങും. | The panel discussion will begin at ten o 'clock. | - |
| fp-ml-en-06 | service | ബസ് ടിക്കറ്റ് വാങ്ങി. | I bought a bus ticket. | - |
| fp-ml-en-07 | billing | റെസ്റ്റോറന്റ് സർവീസ് ചാർജ് ചേർത്തു. | Add the restaurant service charge. | - |
| fp-ml-en-08 | solar | വോൾട്ടേജ് ശ്രേണി 200–800 V ആണ്. | The voltage range is 200-800 V. | - |
| fp-ml-en-09 | solar | മുറിയുടെ വിസ്തീർണ്ണം 50 ചതുരശ്ര മീറ്റർ ആണ്. | The area of the room is 50 square meters. | - |
| fp-ml-en-10 | battery_management | ബാറ്ററിയുടെ ഭാരം 60 കിലോ ആണ്. | The weight of the battery is 60 kg. | - |
| fp-ml-en-11 | battery_management | എന്റെ ഫോണിന്റെ ചാർജ് തീർന്നു. | My phone has run out of charge. | - |
| fp-ml-en-12 | billing | വൈദ്യുതി ബിൽ തയ്യാറാണ്. | The electricity bill is ready. | - |
| fp-ml-en-13 | service | ടിക്കറ്റ് നിരക്ക് കൂടി. | The price of the ticket has increased. | - |
| fp-ml-en-14 | solar | അയാൾ കേബിളിൽ തട്ടി വീണു. | He crashed into the cable and fell. | - |
| fp-ml-en-15 | solar | ഭൂമി സൂര്യനെ ചുറ്റുന്നു. | The Earth orbits around the Sun. | - |
| fp-hi-en-16 | solar | हम मुन्नार की ट्रिप पर गए। | We went on a trip to Munnar. | - |
| fp-hi-en-17 | solar | गेट पर लाइटों की स्ट्रिंग लटकाएँ। | Hang a string of lights over the gate. | - |
| fp-hi-en-18 | battery_management | सेल फोन से फोटो भेजें। | Send a photo with your cell phone. | - |
| fp-hi-en-19 | solar | दफ्तर ग्राउंड फ्लोर पर है। | The office is on the ground floor. | - |
| fp-hi-en-20 | solar | पैनल चर्चा दस बजे शुरू होगी। | The panel discussion will start at ten. | - |
| fp-hi-en-21 | service | बस का टिकट खरीदा। | I bought a bus ticket. | - |
| fp-hi-en-22 | billing | रेस्टोरेंट ने सर्विस चार्ज जोड़ा। | The restaurant added a service charge. | - |
| fp-hi-en-23 | solar | वोल्टेज रेंज 200 से 800 V है। | The voltage range is 200 to 800 V. | - |
| fp-hi-en-24 | solar | कमरा 50 वर्ग मीटर का है। | The room is of 50 square meters. | - |
| fp-hi-en-25 | solar | बैटरी का भार 60 किलो है। | The weight of the battery is 60 kg. | - |
| fp-hi-en-26 | solar | ट्रक में सामान लादें। | Load the goods into the truck. | - |
| fp-hi-en-27 | solar | उसकी क्षमता अद्भुत है। | His ability to do that is simply amazing. | - |
| fp-hi-en-28 | solar | गलती मेरी थी। | It was my fault | - |
| fp-hi-en-29 | solar | पृथ्वी सूर्य के चारों ओर घूमती है। | The Earth orbits around the Sun. | - |
| fp-hi-en-30 | billing | रेस्टोरेंट का बिल ज़्यादा था। | The restaurant had a high bill. | - |
