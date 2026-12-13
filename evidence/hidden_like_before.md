# Hidden-like stress set: before (2026-12-13 10:42, 33.3 s)

eval/hidden_like.jsonl (written 13 Dec, none from the starter kit), engine/api.translate, real model, uncached. Back = the output translated back to English by the same engine (for a non-speaker only).

| direction | inputs | inputs with an error | error | warning | info | general leaks | auto-repaired |
|---|---|---|---|---|---|---|---|
| en-ml | 40 | 5 | 6 | 0 | 5 | 0 | 0 |
| en-hi | 40 | 2 | 2 | 0 | 5 | 0 | 0 |
| ml-en | 40 | 5 | 6 | 4 | 0 | 0 | 0 |
| hi-en | 40 | 6 | 7 | 6 | 0 | 0 | 0 |

## Every input

| id | domain | source | output | back | warnings |
|---|---|---|---|---|---|
| en-ml-01 | solar | Set the export limit to -2.5 kW at night. | രാത്രിയിൽ കയറ്റുമതി പരിധി -2.5 kW ആയി നിശ്ചയിക്കുക. | Set the export limit at night at -2.5 kW. | - |
| en-ml-02 | battery_management | Battery SOC must stay between 20–80% during the monsoon. | മൺസൂൺ കാലത്ത് ബാറ്ററി SOC 20–80%-ന് ഇടയിൽ നിലനിൽക്കണം. | The battery SOC should be between 20-80% during the monsoon. | - |
| en-ml-03 | service | The technician will arrive at 4:30 PM on 15/01/2027. | ടെക്നീഷ്യൻ 15/01/2027-ന് 4:30 PM-ൽ എത്തും. | The technician will arrive at 4:30 PM on 15 / 01 / 27 / 15. | - |
| en-ml-04 | billing | Your invoice INV-2027-0042 of ₹12,450.75 is due on 2027-02-05. | ₹12,450.75-ലെ നിങ്ങളുടെ ഇൻവോയ്സ് INV-2027-0042 2027-02-05-ൽ അടയ്ക്കേണ്ടതാണ്. | Your invoice of ₹ 12,450.75 is due on INV-2027-0042 2027-02-05. | - |
| en-ml-05 | solar | Inverter INV-07 raised alarm E-21 at 06:45 and tripped twice. | ഇൻവെർട്ടർ INV-07 06:45-ൽ അലാറം E-21 ഉയർത്തുകയും രണ്ടുതവണ സംരക്ഷണത്തിനായി യാന്ത്രികമായി ഓഫ് ചെയ്യുകയും ചെയ്തു. | The inverter INV-07 raised the alarm E21 at 06:45 and automatically turned off for protection twice.Â | - |
| en-ml-06 | solar | Do not open the DC isolator unless the inverter shows 0 V. | ഇൻവെർട്ടർ 0 V കാണിക്കുന്നില്ലെങ്കിൽ DC ഐസൊലേറ്റർ തുറക്കരുത്. | Do not open the DC isolator if the inverter does not show 0 V. | - |
| en-ml-07 | battery_management | Charge the battery only if the grid voltage is above 210 V. | ഗ്രിഡ് വോൾട്ടേജ് 210 V-ന് മുകളിലാണെങ്കിൽ മാത്രം ബാറ്ററി ചാർജ് ചെയ്യുക. | Charge the battery only if the grid voltage is above 210 V. | - |
| en-ml-08 | solar | Keep the breaker off until the earth fault is cleared. | എർത്ത് ഫോൾട്ട് നീക്കം ചെയ്യുന്നതുവരെ ബ്രേക്കർ ഓഫ് ചെയ്യുക. | Turn off the breaker until the earth fault is removed. | - |
| en-ml-09 | solar | Generation increased by 12% while grid import decreased by 8%. | വൈദ്യുതി ഉൽപ്പാദനം 12% വർദ്ധിച്ചപ്പോൾ ഗ്രിഡിൽ നിന്നുള്ള വൈദ്യുതി ഇറക്കുമതി 8% കുറഞ്ഞു. | Electricity generation increased by 12% while electricity imports from the grid decreased by 8%. | - |
| en-ml-10 | battery_management | The battery discharged 4.2 kWh overnight and charged 5.1 kWh by noon. | ബാറ്ററി 4.2 kWh ഒറ്റരാത്രികൊണ്ട് ഡിസ്ചാർജ് ചെയ്യുകയും ഉച്ചയോടെ 5.1 kWh ചാർജ് ചെയ്യുകയും ചെയ്തു. | The battery discharged 4.2 kWh overnight and charged 5.1 kWh by afternoon. | - |
| en-ml-11 | solar | Export to the grid fell from 18.6 kWh to 11.2 kWh after the panels were shaded. | പാനലുകൾ നിഴലിട്ടതിന് ശേഷം ഗ്രിഡിലേക്കുള്ള കയറ്റുമതി 18.6 kWh-ൽ നിന്ന് 11.2 kWh-ലേക്ക് താഴ്ന്നു. | Exports to the grid fell from 18.6 kWh to 11.2 kWh after the panels were shaded. | - |
| en-ml-12 | billing | A late fee of $25 will be added if payment is not received by 10 March 2027. | 2027 മാർച്ച് 10 നകം പേയ്മെന്റ് ലഭിച്ചില്ലെങ്കിൽ $25 ന്റെ ലേറ്റ് ഫീസ് ചേർക്കും. | A late fee of $ 25 will be added if payment is not received by March 10, 2027. | error: negation_lost |
| en-ml-13 | billing | A net metering credit of ₹1,830 was applied to your March bill. | നിങ്ങളുടെ മാർച്ച് ബില്ലിൽ ₹1,830 ന്റെ നെറ്റ് മീറ്ററിംഗ് ക്രെഡിറ്റ് പ്രയോഗിച്ചു. | A net metering credit of ₹ 1,830 has been applied to your March bill. | - |
| en-ml-14 | service | Service ticket SR-4471 was closed on 3 Jan 2027 after the meter was replaced. | മീറ്റർ മാറ്റിസ്ഥാപിച്ചതിന് ശേഷം 2027 ജനുവരി 3-ന് സർവീസ് ടിക്കറ്റ് SR-4471 അടച്ചു. | The service ticket SR-4471 was paid for on January 3, 2027, after the meter was replaced. | - |
| en-ml-15 | service | Never clean the panels between 11 AM and 3 PM. | രാവിലെ 11 മണി മുതൽ വൈകുന്നേരം 3 മണി വരെ ഒരിക്കലും പാനലുകൾ വൃത്തിയാക്കരുത്. | Never clean the panels between 11 am and 3 pm. | - |
| en-ml-16 | service | If the alarm E-07 appears again, restart the inverter once and call support. | E-07 എന്ന അലാറം വീണ്ടും പ്രത്യക്ഷപ്പെട്ടാൽ ഒരിക്കൽ ഇൻവെർട്ടർ പുനരാരംഭിക്കുകയും പിന്തുണ വിളിക്കുകയും ചെയ്യുക. | Once the E-07 alarm appears again restart the inverter and call support. | error: conditional_lost |
| en-ml-17 | solar | The current on string 3 dropped to 0.8 A, which is below the expected 8–9 A range. | പിവി സ്ട്രിംഗ് 3-ലെ കറന്റ് പ്രതീക്ഷിച്ച 8–9 A ശ്രേണിയിൽ താഴെയുള്ള 0.8 A-ലേക്ക് താഴ്ന്നു. | The PV String 3rd current dropped to 0.8A below the expected 8-9A range. | - |
| en-ml-18 | solar | The temperature reached 47 °C and the output was limited to 4.5 kW. | താപനില 47 °C-ൽ എത്തുകയും ഔട്ട്പുട്ട് 4.5 kW-ൽ പരിമിതപ്പെടുത്തുകയും ചെയ്തു. | The temperature reached 47 ° C and the output was limited to 4.5 kW. | - |
| en-ml-19 | billing | Please pay €140.00 before 31/12/2026 to avoid disconnection. | വിച്ഛേദനം ഒഴിവാക്കാൻ 31/12/2026-ന് മുമ്പ് ദയവായി €140.00 അടയ്ക്കുക. | Please pay € 140.00 before 31 / 12 / 2026 to avoid disconnection. | - |
| en-ml-20 | battery_management | Cell voltage must not exceed 3.65 V during charging. | ചാർജ് ചെയ്യുമ്പോൾ ബാറ്ററി സെൽ വോൾട്ടേജ് 3.65 V കവിയാൻ പാടില്ല. | The battery cell voltage should not exceed 3.65 V when charging. | - |
| en-ml-21 | solar | The site DEMO-PV-2204 has a capacity of 75 kWp and a 30 kWh battery. | സൈറ്റ് DEMO-PV-2204 ന് 75 kWp ശേഷിയും ഒരു 30 kWh ബാറ്ററിയും ഉണ്ട്. | Site DEMO-PV2204 has a capacity of 75 kWp and a 30 kWh battery. | - |
| en-ml-22 | battery_management | Reduce the charging current by 50% if the battery temperature rises above 45 °C. | ബാറ്ററി താപനില 45 °C-ന് മുകളിൽ ഉയരുകയാണെങ്കിൽ ചാർജിംഗ് കറന്റ് 50% കുറയ്ക്കുക. | Reduce the charging current by 50% if the battery temperature is rising above 45 ° C. | - |
| en-ml-23 | solar | The fault was not caused by the inverter. | ഇൻവെർട്ടർ മൂലമല്ല തകരാർ സംഭവിച്ചത്. | The fault was not caused by the inverter. | error: negation_lost |
| en-ml-24 | solar | Do not export power unless the meter reading is confirmed. | മീറ്റർ റീഡിംഗ് സ്ഥിരീകരിച്ചിട്ടില്ലെങ്കിൽ വൈദ്യുതി കയറ്റുമതി ചെയ്യരുത്. | Do not export electricity if the meter reading is not confirmed. | - |
| en-ml-25 | service | Our engineer cannot visit on Sunday, 20 December. | ഡിസംബർ 20 ഞായറാഴ്ച ഞങ്ങളുടെ എഞ്ചിനീയർക്ക് സന്ദർശിക്കാൻ കഴിയില്ല. | Our engineer can't visit on Sunday, December 20. | - |
| en-ml-26 | solar | Import from the grid should not exceed 3 kW between 6 PM and 10 PM. | ഗ്രിഡിൽ നിന്നുള്ള ഇറക്കുമതി 6 PM നും 10 PM നും ഇടയിൽ 3 kW കവിയാൻ പാടില്ല. | Imports from the grid should not exceed 3 kW between 6 PM and 10 PM. | - |
| en-ml-27 | solar | Yesterday the plant produced 412.5 kWh. The inverter INV-02 stopped at 14:10 because of grid overvoltage. It restarted automatically after 15 minutes. Please check the string fuses before Friday. | ഇന്നലെ സോളാർ പവർ പ്ലാന്റ് 412.5 kWh നിർമ്മിച്ചു. ഗ്രിഡ് ഓവർവോൾട്ടേജ് കാരണം ഇൻവെർട്ടർ INV-02 14:10 ൽ നിർത്തി. 15 മിനിറ്റിനുശേഷം അത് സ്വയമേവ പുനരാരംഭിച്ചു. വെള്ളിയാഴ്ചയ്ക്ക് മുമ്പ് പി. വി. സ്ട്രിംഗ് ഫ്യൂസുകൾ പരിശോധിക്കുക. | Yesterday the solar power plant produced 412.5 kWh. The inverter INV-02 stopped at 14:10 due to grid overvoltage. After 15 minutes it restarted on its own. Check the P.V. string fuses before Friday. | - |
| en-ml-28 | billing | Your bill for November is ₹3,240. It includes a fixed charge of ₹150 and GST at 18%. If you pay by 5 December, you get a 2% discount. Contact support if any amount looks wrong. | നവംബറിലെ നിങ്ങളുടെ ബിൽ ₹3,240 ആണ്. ഇതിൽ ₹150 എന്ന നിശ്ചിത ഫീസും 18%-ലെ ജിഎസ്ടിയും ഉൾപ്പെടുന്നു. ഡിസംബർ 5-നകം നിങ്ങൾ പണം അടയ്ക്കുകയാണെങ്കിൽ നിങ്ങൾക്ക് ഒരു 2% കിഴിവ് ലഭിക്കും. ഏതെങ്കിലും തുക തെറ്റായി തോന്നിയാൽ പിന്തുണയുമായി ബന്ധപ്പെടുക. | Your bill for November is ₹ 3,240. This includes a fixed fee of ₹ 150 plus 18% GST. If you pay by December 5, you'll get a 2% discount. Contact support if any amount seems to be incorrect. | error: date_altered; error: conditional_lost |
| en-ml-29 | battery_management | The battery bank was discharged to 15% last night. Do not let it go below 10%. Charge it from the solar panels first, and use the grid only if the sky stays cloudy until 2 PM. | ബാറ്ററി ബാങ്ക് ഇന്നലെ രാത്രി 15%-ലേക്ക് ഡിസ്ചാർജ് ചെയ്തു. ഇത് 10% ന് താഴേക്ക് പോകാൻ അനുവദിക്കരുത്. ആദ്യം സോളാർ പാനലുകളിൽ നിന്ന് ചാർജ് ചെയ്യുകയും ഉച്ചയ്ക്ക് 2 മണി വരെ ആകാശം മേഘാവൃതമായി തുടരുകയാണെങ്കിൽ മാത്രം ഗ്രിഡ് ഉപയോഗിക്കുകയും ചെയ്യുക. | The battery bank discharged to 15% last night. Don't let it go below 10%. Charge from solar panels first and use the grid only if the sky remains cloudy till 2 pm. | - |
| en-ml-30 | service | The service visit is booked for 9:00–11:00 AM on 22/01/2027. The technician will replace meter M-5521 and test the earthing. The power will be off for about 30 minutes. | 22/01/2027 ന് 9:00–11:00 AM-നായി സർവീസ് സന്ദർശനം ബുക്ക് ചെയ്യുന്നു. ടെക്നീഷ്യൻ മീറ്റർ M-5521 മാറ്റിസ്ഥാപിക്കുകയും എർത്തിംഗ് പരിശോധിക്കുകയും ചെയ്യും. ഏകദേശം 30 മിനിറ്റോളം വൈദ്യുതി നിലയ്ക്കും. | Booking a service visit at 9:00-11:00 AM on 22 / 01 / 27. The technician will replace the meter M-5521 and check the earthing. The power will go out for about 30 minutes. | - |
| en-ml-31 | general | The city council approved a new bus route that will start running on 1 February. | ഫെബ്രുവരി ഒന്നിന് സർവീസ് ആരംഭിക്കുന്ന പുതിയ ബസ് റൂട്ടിന് സിറ്റി കൌൺസിൽ അംഗീകാരം നൽകി. | The city council approved the new bus route, which will start service on February 1. | error: number_missing |
| en-ml-32 | general | The parcel left the warehouse at 7:15 AM and should arrive within 2–3 days. | പാഴ്സൽ 7:15 AM-ൽ വെയർഹൌസിൽ നിന്ന് പുറപ്പെട്ടു, 2–3 ദിവസത്തിനുള്ളിൽ എത്തണം. | The parcel left the warehouse at 7:15 AM and should arrive within 2-3 days. | - |
| en-ml-33 | general | Boil the rice for 12 minutes, then let it rest for 5 minutes before serving. | അരി 12 മിനിറ്റ് തിളപ്പിക്കുക തുടർന്ന് വിളമ്പുന്നതിന് മുമ്പ് 5 മിനിറ്റ് വിശ്രമിക്കുക. | Boil the rice for 12 minutes and rest for 5 minutes before serving. | - |
| en-ml-34 | general | Pull the string tight and tie a double knot before cutting the thread. | നൂൽ മുറിക്കുന്നതിനുമുമ്പ് ചരട് വലുതായി വലിച്ച് ഇരട്ട കെട്ടുക. | Before cutting the thread, pull the string big and tie it in double. | - |
| en-ml-35 | general | The plant on my balcony needs water every two days. | എൻറെ ബാൽക്കണിയിലെ ചെടിക്ക് രണ്ട് ദിവസം കൂടുമ്പോൾ വെള്ളം വേണം. | The plant on my balcony needs water every two days. | - |
| en-ml-36 | general | Our school trip to the museum was cancelled because of heavy rain. | കനത്ത മഴ കാരണം മ്യൂസിയത്തിലേക്കുള്ള ഞങ്ങളുടെ സ്കൂൾ യാത്ര റദ്ദാക്കി. | Our school trip to the museum was cancelled due to heavy rain. | - |
| en-ml-37 | general | The charge for the concert ticket is 500 rupees. | 500 രൂപയാണ് കച്ചേരി ടിക്കറ്റിന്റെ നിരക്ക്. | The concert ticket is priced at Rs 500. | - |
| en-ml-38 | general | She works at a garment factory near the river. | അവൾ നദിക്കടുത്തുള്ള ഒരു വസ്ത്രനിർമ്മാണശാലയിൽ ജോലി ചെയ്യുന്നു. | She works in a garment factory near the river. | - |
| en-ml-39 | general | Add a pinch of salt and stir until the sugar dissolves. | ഒരു നുള്ള് ഉപ്പ് ചേർത്ത് പഞ്ചസാര ലയിക്കുന്നതുവരെ ഇളക്കുക. | Add a pinch of salt and stir until sugar dissolves. | - |
| en-ml-40 | general | The train to Kochi will depart from platform 3 at 18:40. | കൊച്ചിയിലേക്കുള്ള ട്രെയിൻ 18:40-ൽ പ്ലാറ്റ്ഫോം 3-ൽ നിന്ന് പുറപ്പെടും. | The train to Kochi will leave from Platform 3 at 18:40 hrs. | - |
| en-hi-01 | solar | Set the export limit to -2.5 kW at night. | रात में निर्यात सीमा -2.5 kW निर्धारित करें। | Set the export limit at night-2.5 kW. | - |
| en-hi-02 | battery_management | Battery SOC must stay between 20–80% during the monsoon. | बैटरी SOC मानसून के दौरान 20–80% के बीच रहना चाहिए। | The battery SOC should be between 20-80% during the monsoon. | - |
| en-hi-03 | service | The technician will arrive at 4:30 PM on 15/01/2027. | तकनीशियन 15/01/2027 को 4:30 PM पर पहुंचेगा। | Technician will arrive on 15 / 01 / 27 at 4:30 PM. | - |
| en-hi-04 | billing | Your invoice INV-2027-0042 of ₹12,450.75 is due on 2027-02-05. | ₹12,450.75 का आपका चालान INV-2027-0042 2027-02-05 पर देय है। | Your challan of ₹ 12,450.75 is due on INV-2027-0042 2027-02-05. | - |
| en-hi-05 | solar | Inverter INV-07 raised alarm E-21 at 06:45 and tripped twice. | इनवर्टर INV-07 ने 06:45 पर अलार्म E-21 उठाया और सुरक्षा के लिए दो बार स्वचालित रूप से बंद कर दिया। | The inverter INV-07 raised the alarm E21 at 06:45 and turned off automatically twice for safety. | - |
| en-hi-06 | solar | Do not open the DC isolator unless the inverter shows 0 V. | जब तक इन्वर्टर 0 V नहीं दिखाता तब तक DC आइसोलेटर न खोलें। | Do not open the DC isolator until the inverter shows 0 V. | - |
| en-hi-07 | battery_management | Charge the battery only if the grid voltage is above 210 V. | बैटरी को तभी चार्ज करें जब ग्रिड वोल्टेज 210 V से ऊपर हो। | Charge the battery only when the grid voltage is above 210 V. | error: conditional_lost |
| en-hi-08 | solar | Keep the breaker off until the earth fault is cleared. | जब तक पृथ्वी का दोष साफ नहीं हो जाता तब तक ब्रेकर को बंद रखें। | Keep the breaker closed until the earth is cleared of the fault. | - |
| en-hi-09 | solar | Generation increased by 12% while grid import decreased by 8%. | बिजली उत्पादन में 12% की वृद्धि हुई जबकि ग्रिड से बिजली के आयात में 8% की कमी आई। | Power generation increased by 12% while electricity imports from the grid decreased by 8%. | - |
| en-hi-10 | battery_management | The battery discharged 4.2 kWh overnight and charged 5.1 kWh by noon. | बैटरी ने रात भर में 4.2 kWh को डिस्चार्ज किया और दोपहर तक 5.1 kWh को चार्ज कर लिया। | The battery discharged 4.2 kWh overnight and charged 5.1 kWh by noon. | - |
| en-hi-11 | solar | Export to the grid fell from 18.6 kWh to 11.2 kWh after the panels were shaded. | पैनलों के छायांकित होने के बाद ग्रिड में निर्यात 18.6 kWh से 11.2 kWh तक गिर गया। | Exports to the grid fell from 18.6 kWh to 11.2 kWh after the panels were shaded. | - |
| en-hi-12 | billing | A late fee of $25 will be added if payment is not received by 10 March 2027. | यदि 10 मार्च 2027 तक भुगतान प्राप्त नहीं होता है तो $25 का विलंब शुल्क जोड़ा जाएगा। | A $ 25 late fee will be added if payment is not received by March 10, 2027. | - |
| en-hi-13 | billing | A net metering credit of ₹1,830 was applied to your March bill. | आपके मार्च के बिल पर ₹1,830 का शुद्ध मीटरिंग क्रेडिट लागू किया गया था। | A net metering credit of ₹ 1,830 was applied to your March bill. | - |
| en-hi-14 | service | Service ticket SR-4471 was closed on 3 Jan 2027 after the meter was replaced. | मीटर को बदलने के बाद 3 जनवरी 2027 को सेवा टिकट SR-4471 को बंद कर दिया गया था। | The service ticket SR-4471 was discontinued on 3 January 2027 after the meter was replaced. | - |
| en-hi-15 | service | Never clean the panels between 11 AM and 3 PM. | सुबह 11 बजे से दोपहर 3 बजे के बीच कभी भी पैनलों को साफ न करें। | Never clean the panels between 11 a.m. and 3 p.m. | - |
| en-hi-16 | service | If the alarm E-07 appears again, restart the inverter once and call support. | यदि अलार्म E-07 फिर से दिखाई देता है तो इन्वर्टर को एक बार फिर से शुरू करें और समर्थन पर कॉल करें। | If the alarm E-07 reappears, restart the inverter and call support. | - |
| en-hi-17 | solar | The current on string 3 dropped to 0.8 A, which is below the expected 8–9 A range. | पीवी स्ट्रिंग 3 पर करंट 0.8 A तक गिर गया, जो अपेक्षित 8–9 A रेंज से नीचे है। | The current at PV String 3 dropped to 0.8A, which is below the expected 8-9A range. | - |
| en-hi-18 | solar | The temperature reached 47 °C and the output was limited to 4.5 kW. | तापमान 47 °C तक पहुंच गया और उत्पादन 4.5 kW तक सीमित था। | Temperatures reached 47 ° C and production was limited to 4.5 kW. | - |
| en-hi-19 | billing | Please pay €140.00 before 31/12/2026 to avoid disconnection. | डिस्कनेक्शन से बचने के लिए कृपया 31/12/2026 से पहले €140.00 का भुगतान करें। | Please pay € 140.00 before 31 / 12 / 26 to avoid disconnection. | - |
| en-hi-20 | battery_management | Cell voltage must not exceed 3.65 V during charging. | चार्जिंग के दौरान बैटरी सेल वोल्टेज 3.65 V से अधिक नहीं होना चाहिए। | The battery cell voltage should not exceed 3.65 V during charging. | - |
| en-hi-21 | solar | The site DEMO-PV-2204 has a capacity of 75 kWp and a 30 kWh battery. | साइट DEMO-PV-2204 में 75 kWp की क्षमता और एक 30 kWh बैटरी है। | The site DEMO-PV-2204 has a capacity of 75 kWp and a 30 kWh battery. | - |
| en-hi-22 | battery_management | Reduce the charging current by 50% if the battery temperature rises above 45 °C. | यदि बैटरी का तापमान 45 °C से ऊपर बढ़ जाता है तो चार्जिंग करंट को 50% से कम करें। | Reduce the charging current to less than 50% if the battery temperature rises above 45 ° C. | - |
| en-hi-23 | solar | The fault was not caused by the inverter. | गलती इन्वर्टर के कारण नहीं हुई थी। | The error was not caused by the inverter. | - |
| en-hi-24 | solar | Do not export power unless the meter reading is confirmed. | जब तक मीटर रीडिंग की पुष्टि नहीं हो जाती तब तक बिजली का निर्यात न करें। | Do not export electricity until the meter reading has been confirmed. | - |
| en-hi-25 | service | Our engineer cannot visit on Sunday, 20 December. | हमारा इंजीनियर रविवार 20 दिसंबर को नहीं आ सकता। | Our engineer can't come on Sunday December 20. | - |
| en-hi-26 | solar | Import from the grid should not exceed 3 kW between 6 PM and 10 PM. | ग्रिड से आयात शाम 6 बजे से 10 बजे के बीच 3 kW से अधिक नहीं होना चाहिए। | Imports from the grid must not exceed 3 kW between 6 pm and 10 pm. | - |
| en-hi-27 | solar | Yesterday the plant produced 412.5 kWh. The inverter INV-02 stopped at 14:10 because of grid overvoltage. It restarted automatically after 15 minutes. Please check the string fuses before Friday. | कल सौर ऊर्जा संयंत्र ने 412.5 kWh का उत्पादन किया। ग्रिड ओवरवोल्टेज के कारण इन्वर्टर INV-02 14:10 पर बंद हो गया। यह 15 मिनट के बाद स्वचालित रूप से फिर से शुरू हुआ। कृपया शुक्रवार से पहले पी. वी. स्ट्रिंग फ्यूज की जाँच करें। | Yesterday the solar power plant produced 412.5 kWh. The inverter INV-02 shut down at 14:10 due to grid overvoltage. It was restarted automatically after 15 minutes. Please check the P.V. string fuse before Friday. | - |
| en-hi-28 | billing | Your bill for November is ₹3,240. It includes a fixed charge of ₹150 and GST at 18%. If you pay by 5 December, you get a 2% discount. Contact support if any amount looks wrong. | नवंबर के लिए आपका बिल ₹3,240 है। इसमें ₹150 का एक निश्चित शुल्क और 18% पर जीएसटी शामिल है। यदि आप 5 दिसंबर तक भुगतान करते हैं तो आपको 2% छूट मिलती है। यदि कोई राशि गलत लगती है तो सहायता से संपर्क करें। | Your bill for November is ₹ 3,240. This includes a fixed charge of ₹ 150 and GST at 18%. If you pay by December 5th, you get a 2% discount. If an amount seems wrong, contact assistance. | - |
| en-hi-29 | battery_management | The battery bank was discharged to 15% last night. Do not let it go below 10%. Charge it from the solar panels first, and use the grid only if the sky stays cloudy until 2 PM. | बैटरी बैंक को कल रात 15% में डिस्चार्ज कर दिया गया था। इसे 10% से नीचे न जाने दें। इसे पहले सौर पैनलों से चार्ज करें और केवल तभी ग्रिड का उपयोग करें जब दोपहर 2 बजे तक आसमान में बादल छाए रहें। | The battery bank was discharged last night at 15%. Do not let it go below 10%. Charge it first with solar panels and use the grid only if the sky is cloudy until 2 p.m. | error: conditional_lost |
| en-hi-30 | service | The service visit is booked for 9:00–11:00 AM on 22/01/2027. The technician will replace meter M-5521 and test the earthing. The power will be off for about 30 minutes. | सेवा यात्रा 22/01/2027 को 9:00–11:00 AM के लिए बुक की जाती है। तकनीशियन मीटर M-5521 को बदल देगा और अर्थिंग का परीक्षण करेगा। बिजली लगभग 30 मिनट तक बंद रहेगी। | The service trip is booked for 9:00-11:00 AM on 22 / 01 / 27. The technician will replace the meter M-5521 and test the earthing. The power will be off for about 30 minutes. | - |
| en-hi-31 | general | The city council approved a new bus route that will start running on 1 February. | नगर परिषद ने एक नए बस मार्ग को मंजूरी दे दी जो 1 फरवरी से चलना शुरू हो जाएगा। | The city council approved a new bus route that will start running on February 1. | - |
| en-hi-32 | general | The parcel left the warehouse at 7:15 AM and should arrive within 2–3 days. | पार्सल गोदाम से 7:15 AM पर चला गया और 2–3 दिनों के भीतर आना चाहिए। | The parcel left the warehouse at 7:15 AM and should arrive within 2-3 days. | - |
| en-hi-33 | general | Boil the rice for 12 minutes, then let it rest for 5 minutes before serving. | चावल को 12 मिनट उबालें फिर परोसने से पहले इसे 5 मिनट के लिए आराम करने दें। | Boil the rice for 12 minutes then let it rest for 5 minutes before serving. | - |
| en-hi-34 | general | Pull the string tight and tie a double knot before cutting the thread. | धागे को कसकर खींचें और धागे को काटने से पहले एक दोहरी गाँठ बाँधें। | Pull the thread tightly and tie a double knot before cutting the thread. | - |
| en-hi-35 | general | The plant on my balcony needs water every two days. | मेरी बालकनी के पौधे को हर दो दिन में पानी की जरूरत होती है। | My balcony plant needs water every two days. | - |
| en-hi-36 | general | Our school trip to the museum was cancelled because of heavy rain. | भारी बारिश के कारण संग्रहालय की हमारी स्कूल यात्रा रद्द कर दी गई थी। | Our school trip to the museum was cancelled because of heavy rain. | - |
| en-hi-37 | general | The charge for the concert ticket is 500 rupees. | कॉन्सर्ट के टिकट का शुल्क 500 रुपये है। | The fee for the concert ticket is Rs. | - |
| en-hi-38 | general | She works at a garment factory near the river. | वह नदी के पास एक परिधान कारखाने में काम करती है। | She works in a garment factory near the river. | - |
| en-hi-39 | general | Add a pinch of salt and stir until the sugar dissolves. | एक चुटकी नमक डालें और चीनी घुलने तक हिलाएं। | Add a pinch of salt and stir until the sugar dissolves. | - |
| en-hi-40 | general | The train to Kochi will depart from platform 3 at 18:40. | कोच्चि के लिए ट्रेन 18:40 पर प्लेटफॉर्म 3 से प्रस्थान करेगी। | The train to Kochi will depart from Platform 3 at 18:40. | - |
| ml-en-01 | solar | ഇൻവെർട്ടർ E-21 കാണിക്കുന്നു, grid export 125.4 kWh. | Inverter E21 shows: Grid export 125.4 kWh. |  | error: number_missing; error: id_altered |
| ml-en-02 | battery_management | ബാറ്ററി ചാർജ് 20%-ൽ താഴെ പോകരുത്. | The battery charge should not go below 20%. |  | - |
| ml-en-03 | solar | ഇന്നലെ പ്ലാന്റ് 312.6 kWh വൈദ്യുതി ഉൽപ്പാദിപ്പിച്ചു. | Yesterday the plant produced 312.6 kWh of power. |  | - |
| ml-en-04 | solar | INV-03 ഇൻവെർട്ടർ രാവിലെ 7:45-ന് ഓഫായി. | The INV-03 inverter went off at 7:45 a.m. |  | - |
| ml-en-05 | solar | ഫോൾട്ട് പരിഹരിക്കുന്നതുവരെ ഇൻവെർട്ടർ റീസ്റ്റാർട്ട് ചെയ്യരുത്. | Do not restart the inverter until the fault has been fixed. |  | - |
| ml-en-06 | billing | നിങ്ങളുടെ ബിൽ തുക ₹2,450 ആണ്, അവസാന തീയതി 15/01/2027. | Your bill amount is ₹ 2,450: Last date is 15 / 01 / 2022.pdf |  | error: number_missing; warning: number_added |
| ml-en-07 | solar | ഗ്രിഡ് വോൾട്ടേജ് 250 V-ന് മുകളിലാണെങ്കിൽ എക്സ്പോർട്ട് നിർത്തുക. | Stop exporting if the grid voltage is above 250 V. |  | - |
| ml-en-08 | battery_management | ബാറ്ററി ഡിസ്ചാർജ് ചെയ്യുമ്പോൾ താപനില 45 °C കവിയരുത്. | The temperature should not exceed 45 ° C when the battery is discharged. |  | error: unit_missing |
| ml-en-09 | service | ടെക്നീഷ്യൻ നാളെ ഉച്ചയ്ക്ക് 2 മണിക്ക് വരും. | The technician will arrive at 2 pm tomorrow. |  | - |
| ml-en-10 | service | സർവീസ് ടിക്കറ്റ് SR-1029 അടച്ചു. | The service ticket SR-1029 is paid for. |  | - |
| ml-en-11 | solar | ഈ മാസം ഗ്രിഡിൽ നിന്നുള്ള ഇറക്കുമതി 15% കുറഞ്ഞു. | Imports from the grid fell 15% this month. |  | - |
| ml-en-12 | solar | സോളാർ പാനലുകളിൽ പൊടി ഉള്ളതിനാൽ ഉൽപ്പാദനം കുറഞ്ഞു. | The presence of dust in the solar panels has reduced production. |  | - |
| ml-en-13 | billing | മീറ്റർ റീഡിംഗ് സ്ഥിരീകരിക്കാതെ പണം അടയ്ക്കരുത്. | Do not pay without verifying the meter reading. |  | - |
| ml-en-14 | billing | നെറ്റ് മീറ്ററിംഗ് ക്രെഡിറ്റ് ₹640 നിങ്ങളുടെ അക്കൗണ്ടിൽ ചേർത്തു. | Add the Net Metering Credit 640 to your account. |  | error: unit_missing |
| ml-en-15 | solar | സ്ട്രിംഗ് 2-ലെ കറന്റ് -0.5 A ആയി രേഖപ്പെടുത്തി. | The current in string 2 is recorded as -0.5 A. |  | - |
| ml-en-16 | battery_management | ബാറ്ററി 80% വരെ മാത്രം ചാർജ് ചെയ്യുക. | Charge the battery to only 80%. |  | warning: conditional_lost |
| ml-en-17 | solar | മഴയുള്ള ദിവസങ്ങളിൽ ഉൽപ്പാദനം 30–40% വരെ കുറയാം. | On rainy days, production can be reduced by 30-40%. |  | - |
| ml-en-18 | service | ബ്രേക്കർ ട്രിപ്പ് ആയാൽ ഉടൻ ഞങ്ങളെ വിളിക്കുക. | Give us a call as soon as you have a breaker trip. |  | - |
| ml-en-19 | service | പാനൽ വൃത്തിയാക്കുന്നതിന് മുമ്പ് DC ഐസൊലേറ്റർ ഓഫ് ചെയ്യുക. | Turn off the DC isolator before cleaning the panel. |  | - |
| ml-en-20 | service | 2027 മാർച്ച് 3-ന് ഇൻസ്പെക്ഷൻ നടക്കും. | The inspection will take place on March 3, 2027. |  | - |
| ml-en-21 | battery_management | ബാറ്ററി ചാർജ് ചെയ്യുന്നില്ല, പക്ഷേ ഡിസ്ചാർജ് ചെയ്യുന്നു. | The battery does not charge but is discharged. |  | - |
| ml-en-22 | solar | എക്സ്പോർട്ട് കൂടി, ഇമ്പോർട്ട് കുറഞ്ഞു. | Exports increased and imports decreased. |  | - |
| ml-en-23 | billing | നിങ്ങളുടെ ഇൻവോയ്സ് INV-2027-118-ലെ തുക $120.50 ആണ്. | The amount of your invoice INV-2027-118 is $ 120.50. |  | - |
| ml-en-24 | service | എർത്തിംഗ് ഇതുവരെ പരിശോധിച്ചിട്ടില്ല. | The Earthing has not yet been verified. |  | warning: conditional_lost |
| ml-en-25 | solar | ഇന്ന് രാവിലെ 10:15-ന് ഇൻവെർട്ടർ E-07 അലാറം കാണിച്ചു. ഞങ്ങൾ അത് റീസ്റ്റാർട്ട് ചെയ്തു. ഇപ്പോൾ ഉൽപ്പാദനം സാധാരണ നിലയിലാണ്. | The inverter showed an E-07 alarm at 10:15 this morning. We have restarted it. Production is now at a normal level. |  | - |
| ml-en-26 | billing | നവംബർ മാസത്തെ ബിൽ ₹1,980 ആണ്. ഡിസംബർ 10-ന് മുമ്പ് അടച്ചാൽ 2% ഇളവ് ലഭിക്കും. വൈകിയാൽ ₹50 പിഴ ഈടാക്കും. | The bill for the month of November is ₹ 1,980. 2% off if paid before December 10. A fine of ₹ 50 will be levied if it is late. |  | - |
| ml-en-27 | battery_management | ബാറ്ററി ഇന്നലെ രാത്രി 12% വരെ ഡിസ്ചാർജ് ആയി. 10%-ൽ താഴെ പോകാൻ അനുവദിക്കരുത്. ആദ്യം സോളാറിൽ നിന്ന് ചാർജ് ചെയ്യുക. | The battery was discharged up to 12% last night. Don't let it go below 10%. Charge from the solar first. |  | - |
| ml-en-28 | service | സർവീസ് സന്ദർശനം 22/01/2027-ന് രാവിലെ 9 മുതൽ 11 വരെയാണ്. ടെക്നീഷ്യൻ മീറ്റർ M-5521 മാറ്റും. ഏകദേശം 30 മിനിറ്റ് വൈദ്യുതി ഉണ്ടാകില്ല. | Service visit 22 / 01 / 27 from 9 am to 11 am. The technician will change the meter M-5521. There will be no power for about 30 minutes. |  | error: number_missing; warning: number_added |
| ml-en-29 | general | നാളെ സ്കൂളിന് അവധിയാണ്. | Tomorrow is a holiday for school. |  | - |
| ml-en-30 | general | ഈ കറി ഉണ്ടാക്കാൻ 20 മിനിറ്റ് എടുക്കും. | It takes 20 minutes to make this curry. |  | - |
| ml-en-31 | general | നൂൽ സൂചിയിൽ കോർത്ത് രണ്ട് തവണ കെട്ടുക. | Twice tie the cord on the yarn needle. |  | - |
| ml-en-32 | general | ട്രെയിൻ വൈകുന്നേരം 6:40-ന് എറണാകുളത്ത് എത്തും. | The train will reach Ernakulam at 6:40 pm. |  | - |
| ml-en-33 | general | നഗരസഭ ഫെബ്രുവരി 1 മുതൽ പുതിയ ബസ് റൂട്ട് ആരംഭിക്കും. | The municipality will start the new bus route from February 1. |  | - |
| ml-en-34 | general | എന്റെ വീട്ടിലെ ചെടികൾക്ക് എല്ലാ ദിവസവും വെള്ളം ഒഴിക്കണം. | The plants in my house need to be watered every day. |  | - |
| ml-en-35 | general | പാർസൽ 2–3 ദിവസത്തിനുള്ളിൽ എത്തും. | The parcel will arrive in 2-3 days. |  | - |
| ml-en-36 | general | അരി 12 മിനിറ്റ് വേവിക്കുക. | Cook the rice for 12 minutes. |  | - |
| ml-en-37 | service | Inverter ഓഫ് ആണ്, please check ചെയ്യുക. | The inverter is off: please check. |  | - |
| ml-en-38 | battery_management | Battery SOC 35% ആണ്, grid import തുടരുന്നു. | Battery SOC is 35%: Continues to import grid. |  | - |
| ml-en-39 | battery_management | ഗ്രിഡ് ലഭ്യമല്ലെങ്കിൽ ബാറ്ററിയിൽ നിന്ന് മാത്രം വൈദ്യുതി ഉപയോഗിക്കുക. | Use electricity only from the battery if the grid isn't available. |  | - |
| ml-en-40 | service | കണക്ഷൻ പരിശോധിക്കുന്നതുവരെ സിസ്റ്റം ഓൺ ചെയ്യരുത്. | Do not turn on the system until the connection is checked. |  | - |
| hi-en-01 | solar | इन्वर्टर E-21 दिखा रहा है, grid export 125.4 kWh है। | Showing inverter E21: Grid export is 125.4 kWh. |  | error: number_missing; error: id_altered |
| hi-en-02 | battery_management | बैटरी चार्ज 20% से नीचे नहीं जाना चाहिए। | The battery charge should not go below 20%. |  | - |
| hi-en-03 | solar | कल प्लांट ने 312.6 kWh बिजली पैदा की। | Yesterday the plant generated 312.6 kWh of power. |  | - |
| hi-en-04 | solar | INV-03 इन्वर्टर सुबह 7:45 बजे बंद हो गया। | The INV-03 inverter shut down at 7:45 am. |  | - |
| hi-en-05 | solar | जब तक फॉल्ट ठीक नहीं होता, इन्वर्टर को रीस्टार्ट न करें। | Do not restart the inverter until the fault is fixed. |  | - |
| hi-en-06 | billing | आपका बिल ₹2,450 है, अंतिम तिथि 15/01/2027 है। | Your bill is ₹ 2,450. The due date is 15 / 01 / 2022. |  | error: number_missing; warning: number_added |
| hi-en-07 | solar | अगर ग्रिड वोल्टेज 250 V से ऊपर है तो एक्सपोर्ट बंद करें। | If the grid voltage is above 250 V, turn off the export. |  | - |
| hi-en-08 | battery_management | डिस्चार्ज के दौरान बैटरी का तापमान 45 °C से अधिक नहीं होना चाहिए। | The temperature of the battery during discharge should not exceed 45 ° C. |  | error: unit_missing |
| hi-en-09 | service | तकनीशियन कल दोपहर 2 बजे आएगा। | The technician will arrive tomorrow at 2 p.m. |  | - |
| hi-en-10 | service | सर्विस टिकट SR-1029 बंद कर दिया गया है। | The service ticket SR-1029 has been discontinued. |  | - |
| hi-en-11 | solar | इस महीने ग्रिड से आयात 15% कम हुआ। | Imports from the grid were down 15% this month. |  | - |
| hi-en-12 | solar | सोलर पैनलों पर धूल होने से उत्पादन घट गया। | The dust on the solar panels reduced the output. |  | - |
| hi-en-13 | billing | मीटर रीडिंग की पुष्टि किए बिना भुगतान न करें। | Do not pay without verifying the meter reading. |  | - |
| hi-en-14 | billing | नेट मीटरिंग क्रेडिट ₹640 आपके खाते में जोड़ा गया। | Net Metering Credit 640 added to your account. |  | error: unit_missing |
| hi-en-15 | solar | स्ट्रिंग 2 का करंट -0.5 A दर्ज किया गया। | The current of string 2 was recorded as -0.5 A. |  | - |
| hi-en-16 | battery_management | बैटरी को केवल 80% तक चार्ज करें। | Charge the battery to 80% only. |  | warning: conditional_lost |
| hi-en-17 | solar | बारिश के दिनों में उत्पादन 30–40% तक घट सकता है। | On rainy days, the yield may decrease by 30-40%. |  | - |
| hi-en-18 | service | अगर ब्रेकर ट्रिप हो जाए तो तुरंत हमें कॉल करें। | Call us right away if the breaker trip happens. |  | - |
| hi-en-19 | service | पैनल साफ करने से पहले DC आइसोलेटर बंद करें। | Turn off the DC isolator before cleaning the panel. |  | - |
| hi-en-20 | service | निरीक्षण 3 मार्च 2027 को होगा। | The inspection will take place on March 3, 2027. |  | - |
| hi-en-21 | battery_management | बैटरी चार्ज नहीं हो रही, लेकिन डिस्चार्ज हो रही है। | The battery is not charging, but it is discharging. |  | - |
| hi-en-22 | solar | एक्सपोर्ट बढ़ा और इंपोर्ट घटा। | Exports increased and imports decreased. |  | - |
| hi-en-23 | billing | आपके इनवॉइस INV-2027-118 की राशि $120.50 है। | The amount of your invoice INV-2027-118 is $ 120.50. |  | - |
| hi-en-24 | service | अर्थिंग की जाँच अभी तक नहीं की गई है। | The earth has not yet been examined. |  | warning: conditional_lost |
| hi-en-25 | solar | आज सुबह 10:15 बजे इन्वर्टर ने E-07 अलार्म दिखाया। हमने उसे रीस्टार्ट किया। अब उत्पादन सामान्य है। | At 10:15 this morning the inverter showed the E-07 alarm. We restarted it. Production is now back to normal. |  | - |
| hi-en-26 | billing | नवंबर का बिल ₹1,980 है। 10 दिसंबर से पहले भुगतान करने पर 2% छूट मिलेगी। देर होने पर ₹50 जुर्माना लगेगा। | The November bill is ₹ 1,980. There will be a 2% discount if you pay before December 10. There will be a ₹ 50 penalty for being late. |  | - |
| hi-en-27 | battery_management | बैटरी कल रात 12% तक डिस्चार्ज हो गई। इसे 10% से नीचे न जाने दें। पहले सोलर से चार्ज करें। | The battery discharged up to 12% last night. Do not let it go below 10%. Charge it with a solar battery first. |  | - |
| hi-en-28 | service | सर्विस विज़िट 22/01/2027 को सुबह 9 से 11 बजे तक है। तकनीशियन मीटर M-5521 बदलेगा। लगभग 30 मिनट बिजली नहीं रहेगी। | Service visit is from 9 to 11 am on 22 / 01 / 27. The technician will change the meter M-5521. There will be no power for about 30 minutes. |  | error: number_missing; warning: number_added; warning: conditional_lost |
| hi-en-29 | general | कल स्कूल की छुट्टी है। | It is a school holiday tomorrow. |  | - |
| hi-en-30 | general | यह सब्ज़ी बनाने में 20 मिनट लगते हैं। | It takes 20 minutes to make this vegetable. |  | - |
| hi-en-31 | general | सुई में धागा डालकर दो बार गाँठ लगाएँ। | Put the thread in the needle and knot it twice. |  | - |
| hi-en-32 | general | ट्रेन शाम 6:40 बजे दिल्ली पहुँचेगी। | The train will reach Delhi at 6:40 pm. |  | - |
| hi-en-33 | general | नगर निगम 1 फरवरी से नया बस रूट शुरू करेगा। | The city corporation will start the new bus route from February 1. |  | - |
| hi-en-34 | general | मेरे घर के पौधों को रोज़ पानी देना पड़ता है। | I have to water the plants in my house every day. |  | - |
| hi-en-35 | general | पार्सल 2–3 दिनों में पहुँच जाएगा। | The parcel will arrive in 2-3 days. |  | - |
| hi-en-36 | general | चावल को 12 मिनट तक उबालें। | Boil the rice for 12 minutes. |  | warning: conditional_lost |
| hi-en-37 | service | Inverter बंद है, please check करें। | The inverter is turned off: please check. |  | - |
| hi-en-38 | battery_management | Battery SOC 35% है, grid import जारी है। | Battery SOC is 35%: Grid continues to import. |  | - |
| hi-en-39 | battery_management | अगर ग्रिड उपलब्ध नहीं है तो केवल बैटरी से बिजली इस्तेमाल करें। | If the grid isn't available, only use the power from the battery. |  | error: negation_lost |
| hi-en-40 | service | कनेक्शन जाँचने तक सिस्टम चालू न करें। | Do not start the system until you have checked the connection. |  | - |
