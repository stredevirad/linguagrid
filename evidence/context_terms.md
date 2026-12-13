# Context contrast per term (I3)

`scripts/context_terms.py` on `eval/context_terms.json`: 70/70 cases pass. Real IndicTrans2 200M, uncached. Each sentence is translated with its domain and with domain `general`.
Checks: the domain output has the expected stem; general has no context change and keeps the everyday word; the two outputs differ (except cases marked already right: the bare model already reads them in the domain sense, the rule only guards other wordings).

| case | domain | source | with domain | general | applied | result |
|---|---|---|---|---|---|---|
| en-ml-load | solar | The load is too high. | ഇലക്ട്രിക്കൽ ലോഡ് വളരെ കൂടുതലാണ്. | ലോഡ് വളരെ കൂടുതലാണ്. | load -> electrical load | pass |
| en-hi-load | solar | The load is too high. | बिजली का भार बहुत अधिक है। | भार बहुत अधिक है। | load -> electrical load | pass |
| en-ml-trip | solar | There was a trip at 3 PM. | ഉച്ചക്ക് 3 മണിക്ക് ഒരു സർക്യൂട്ട് ബ്രേക്കർ ട്രിപ്പ് ഉണ്ടായിരുന്നു. | ഉച്ചക്ക് 3 മണിക്ക് ഒരു യാത്ര ഉണ്ടായിരുന്നു. | trip -> breaker trip; breaker -> circuit breaker | pass |
| en-hi-trip | solar | There was a trip at 3 PM. | दोपहर 3 बजे एक सर्किट ब्रेकर ट्रिप थी। | दोपहर 3 बजे एक यात्रा थी। | trip -> breaker trip; breaker -> circuit breaker | pass |
| en-ml-fault | solar | The fault is in the cable. | കേബിളിലാണ് ഇലക്ട്രിക്കൽ ഫോൾട്ട്. | കേബിളിലാണ് തകരാർ. | The fault -> The electrical fault | pass |
| en-hi-fault | solar | The fault is in the cable. | विद्युत दोष केबल में है। | त्रुटि केबल में है। | The fault -> The electrical fault | pass |
| en-ml-panel | solar | Clean the panel. | സോളാർ പാനൽ വൃത്തിയാക്കുക. | പാനൽ വൃത്തിയാക്കുക. | panel -> solar panel | pass |
| en-hi-panel | solar | Clean the panel. | सौर पैनल को साफ करें। | पैनल को साफ करें। | panel -> solar panel | pass |
| en-ml-array | solar | The array is offline. | സോളാർ പാനൽ നിര ഓഫ്‌ലൈനാണ്. | ഈ ശ്രേണി ഓഫ്‌ലൈനാണ്. | array -> solar panel array | pass |
| en-hi-array | solar | The array is offline. | सौर पैनल सरणी ऑफ़लाइन है। | सरणी ऑफ़लाइन है। | array -> solar panel array | pass |
| en-ml-string | solar | The string is damaged. | പി. വി. സ്ട്രിങ്ങിന് കേടുപാടുകൾ സംഭവിച്ചിട്ടുണ്ട്. | സ്ട്രിങ്ങിന് കേടുപാടുകൾ സംഭവിച്ചിട്ടുണ്ട്. | string -> PV string | pass |
| en-hi-string | solar | The string is damaged. | पी. वी. स्ट्रिंग क्षतिग्रस्त हो गई है। | डोरी क्षतिग्रस्त हो गई है। | string -> PV string | pass |
| en-ml-meter | solar | Read the meter. | വൈദ്യുതി മീറ്റർ വായിക്കുക. | മീറ്റർ വായിക്കുക. | meter -> electricity meter | pass |
| en-hi-meter | solar | Read the meter. | बिजली का मीटर पढ़ें। | मीटर पढ़ें। | meter -> electricity meter | pass |
| en-ml-net metering | billing | Net metering is active. | കയറ്റുമതി ചെയ്യുന്ന വൈദ്യുതിക്കുള്ള നെറ്റ് മീറ്ററിംഗ് സജീവമാണ്. | നെറ്റ് മീറ്ററിംഗ് സജീവമാണ്. | Net metering -> Net metering for exported electricity | pass |
| en-hi-net metering | billing | Net metering is active. | निर्यातित बिजली के लिए नेट मीटरिंग सक्रिय है। | नेट मीटरिंग सक्रिय है। | Net metering -> Net metering for exported electricity | pass |
| en-ml-breaker | solar | The breaker is off. | സർക്യൂട്ട് ബ്രേക്കർ ഓഫ് ആണ്. | ബ്രേക്കർ ഓഫ് ആണ്. | breaker -> circuit breaker | pass |
| en-hi-breaker | solar | The breaker is off. | सर्किट ब्रेकर बंद है। | ब्रेकर बंद है। | breaker -> circuit breaker | pass |
| en-ml-earth | solar | Check the earth connection. | എർത്തിംഗ് കണക്ഷൻ പരിശോധിക്കുക. | എർത്ത് കണക്ഷൻ പരിശോധിക്കുക. | earth -> earthing | pass |
| en-hi-earth | solar | Check the earth connection. | अर्थिंग कनेक्शन की जाँच करें। | पृथ्वी कनेक्शन की जाँच करें। | earth -> earthing | pass |
| en-ml-cell | battery_management | One cell is damaged. | ഒരു ബാറ്ററി സെല്ലിന് കേടുപാടുകൾ സംഭവിച്ചു. | ഒരു കോശത്തിന് കേടുപാടുകൾ സംഭവിച്ചു. | cell -> battery cell | pass |
| en-hi-cell | battery_management | One cell is damaged. | एक बैटरी सेल क्षतिग्रस्त है। | एक कोशिका क्षतिग्रस्त हो जाती है। | cell -> battery cell | pass |
| en-ml-discharge | battery_management | The discharge was high. | ബാറ്ററി ഡിസ്ചാർജ് ഉയർന്നതായിരുന്നു. | ഡിസ്ചാർജ് ഉയർന്ന നിലയിലായിരുന്നു. | discharge -> battery discharge | pass |
| en-hi-discharge | battery_management | The discharge was high. | बैटरी का निर्वहन अधिक था। | निर्वहन अधिक था। | discharge -> battery discharge | pass |
| en-ml-capacity | solar | Check the capacity. | ഇൻസ്റ്റാൾ ചെയ്ത ശേഷി പരിശോധിക്കുക. | ശേഷി പരിശോധിക്കുക. | capacity -> installed capacity | pass |
| en-hi-capacity | solar | Check the capacity. | स्थापित क्षमता की जाँच करें। | क्षमता की जाँच करें। | capacity -> installed capacity | pass |
| en-ml-charge | battery_management | The charge is too high. | ബാറ്ററി ചാർജ് ലെവൽ വളരെ ഉയർന്നതാണ്. | ചാർജ് വളരെ കൂടുതലാണ്. | The charge -> The battery charge level | pass |
| en-hi-charge | battery_management | The charge is too high. | बैटरी चार्ज का स्तर बहुत अधिक है। | शुल्क बहुत अधिक है। | The charge -> The battery charge level | pass |
| en-ml-bill | billing | The bill is ready. | വൈദ്യുതി ബിൽ തയ്യാറായി. | ബിൽ തയ്യാറായി. | bill -> electricity bill | pass |
| en-hi-bill | billing | The bill is ready. | बिजली का बिल तैयार है। | बिल तैयार है। | bill -> electricity bill | pass |
| en-ml-credit | billing | The credit was applied. | ഈ ക്രെഡിറ്റ് വൈദ്യുതി ബില്ലിലേക്ക് ചേർത്തു. | ക്രെഡിറ്റ് അപേക്ഷിച്ചു. | credit was applied -> credit was added to the bill; bill -> electricity bill | pass |
| en-hi-credit | billing | The credit was applied. | क्रेडिट को बिजली के बिल में जोड़ा गया था। | क्रेडिट का आवेदन किया गया था। | credit was applied -> credit was added to the bill; bill -> electricity bill | pass |
| en-ml-service | solar | The service starts tomorrow. | മെയിന്റനൻസ് സർവീസ് നാളെ ആരംഭിക്കും. | സർവീസ് നാളെ തുടങ്ങും. | service -> maintenance service | pass |
| en-hi-service | solar | The service starts tomorrow. | रखरखाव सेवा कल से शुरू हो जाएगी। | कल से सेवा शुरू हो जाएगी। | service -> maintenance service | pass |
| en-ml-ticket | service | Close the ticket. | സർവീസ് ടിക്കറ്റ് സ്റ്റാറ്റസ് ക്ലോസ്ഡ് ആക്കി മാറ്റുക. | ടിക്കറ്റ് അടയ്ക്കുക. | Close the ticket -> Change the service ticket status to closed | pass |
| en-hi-ticket | service | Close the ticket. | सेवा टिकट को बंद के रूप में चिह्नित करें। | टिकट बंद कर दें। | Close the ticket -> Mark the service ticket as closed | pass |
| ml-en-load | solar | ഭാരം വളരെ കൂടുതലാണ്. | The load is too much. | The weight is too much. | weight -> load | pass |
| hi-en-load | solar | भार बहुत अधिक है। | The load is too much. | The weight is too much. | weight -> load | pass |
| ml-en-trip | solar | ഇൻവെർട്ടറിന്റെ ട്രിപ്പ് പരിശോധിക്കുക. | Check the protective trip of the inverter. | Check the trip of the inverter. | trip -> protective trip | pass |
| hi-en-trip | solar | इन्वर्टर की ट्रिप की जाँच करें। | Check the protective trip of the inverter. | Check the trip to the inverter. | trip to the -> trip of the; trip -> protective trip | pass |
| ml-en-fault | solar | കേബിളിൽ തകരാർ ഉണ്ട്. | There is a fault in the cable. | There is a break in the cable. | break -> fault | pass |
| hi-en-fault | solar | केबल में त्रुटि है। | There is a fault with the cable. | There is an error with the cable. | error -> fault | pass |
| ml-en-panel | solar | പാനൽ വൃത്തിയാക്കുക. | Clean up the solar panel. | Clean up the panel. | panel -> solar panel | pass |
| hi-en-panel | solar | पैनल को साफ करें। | Let's clear out the solar panel. | Let's clear out the panel. | panel -> solar panel | pass |
| ml-en-array | solar | ഈ നിര ഓഫ്‌ലൈനാണ്. | This array is offline. | This column is offline. | column -> array | pass |
| hi-en-array | solar | सौर पैनलों की श्रृंखला ऑफ़लाइन है। | The array of solar panels is offline. | The range of solar panels is offline. | range -> array | pass |
| ml-en-string | solar | സ്ട്രിങ് കേടായി. | The PV string has been damaged. | The string has been corrupted. | string -> PV string; corrupted -> damaged | pass |
| hi-en-string | solar | स्ट्रिंग खराब हो गई है। | The PV string has been damaged. | The string has been corrupted. | string -> PV string; corrupted -> damaged | pass |
| ml-en-meter | solar | മീറ്റർ റീഡിംഗ് എടുക്കുക. | Take the electricity meter reading. | Take the meter reading. | meter -> electricity meter | pass |
| hi-en-meter | solar | मीटर रीडिंग लें। | Take the electricity meter reading. | Take the meter reading. | meter -> electricity meter | pass |
| ml-en-net metering | billing | നെറ്റ് മീറ്ററിംഗ് സജീവമാണ്. | Net metering is active. | The net metering is active. | The net metering -> Net metering | pass |
| hi-en-net metering | billing | नेट मीटरिंग सक्रिय है। | Net metering is active. | The net metering is active. | The net metering -> Net metering | pass |
| ml-en-breaker | solar | ബ്രേക്കർ ഓഫ് ചെയ്യുക. | Turn off the circuit breaker. | Turn off the breaker. | breaker -> circuit breaker | pass |
| hi-en-breaker | solar | ब्रेकर बंद करें। | Turn off the circuit breaker | Turn off the breaker | breaker -> circuit breaker | pass |
| ml-en-earth | solar | എർത്ത് കണക്ഷൻ പരിശോധിക്കുക. | Check the earthing connection. | Check the earth connection. | earth -> earthing | pass |
| hi-en-earth | solar | पृथ्वी कनेक्शन की जाँच करें। | Check for the earthing connection. | Check for the connection to the Earth. | connection to the Earth -> earthing connection | pass |
| ml-en-cell | battery_management | ഒരു സെൽ കേടായി. | One of the battery cells was damaged. | One of the cells was damaged. | cells -> battery cells | pass |
| hi-en-cell | battery_management | एक सेल खराब है। | One of the battery cells is a bad one. | One of the cells is a bad one. | cells -> battery cells | pass |
| ml-en-discharge | battery_management | ഡിസ്ചാർജ് കൂടുതലായിരുന്നു. | The battery discharge was much higher. | The discharge was much higher. | discharge -> battery discharge | pass |
| hi-en-discharge | battery_management | डिस्चार्ज बहुत अधिक था। | The battery discharge was very high. | The discharge was very high. | discharge -> battery discharge | pass |
| ml-en-capacity | solar | ശേഷി പരിശോധിക്കുക. | Take a look at the capacity. | Take a look at the capacity. |  | pass |
| hi-en-capacity | solar | क्षमता की जांच करें। | Let's take a look at the capacity. | Let's take a look at the capabilities. | capabilities -> capacity | pass |
| ml-en-charge | battery_management | ചാർജ് കൂടുതലാണ്. | The battery charge is a lot more. | The charge is a lot more. | charge -> battery charge | pass |
| hi-en-charge | battery_management | चार्ज बहुत अधिक है। | The battery charge is much more. | The charge is much more. | charge -> battery charge | pass |
| ml-en-bill | billing | ക്രെഡിറ്റ് ബില്ലിൽ ചേർത്തു. | Add it to the bill as a credit. | Add it to the bill of credit. | bill of credit -> bill as a credit | pass |
| hi-en-bill | billing | क्रेडिट बिल में जोड़ा गया। | Added to the bill as a credit. | Added to the bill of credit. | bill of credit -> bill as a credit | pass |
| ml-en-service | solar | സർവീസ് നാളെ തുടങ്ങും. | The maintenance service is scheduled to begin tomorrow. | The service is scheduled to begin tomorrow. | service -> maintenance service | pass |
| hi-en-service | solar | सेवा कल से शुरू होगी। | The maintenance service will start from tomorrow. | The service will start from tomorrow. | service -> maintenance service | pass |
| ml-en-ticket | service | ടിക്കറ്റ് അടയ്ക്കുക. | Close the service ticket. | Pay the ticket. | Pay -> Close; ticket -> service ticket | pass |
| hi-en-ticket | service | टिकट बंद कर दें। | Close the service ticket and you will be sent back to your destination. | Close the ticket and you will be sent back to your destination. | ticket -> service ticket | pass |
