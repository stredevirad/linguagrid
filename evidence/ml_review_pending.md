# Malayalam review pending

Machine translations made by MADLAD-400 (13 Dec 2026) that no human has reviewed yet. Lines with a human
translation (data/seed_tm.csv or a UI edit) are left out. Fix a line in the App UI strings tab (click the
cell) or in Glossary & Memory; a fix is stored as a human translation and wins from then on.

## field_app strings (4)

| # | key | English | Malayalam |
|---|---|---|---|
| 1 | `app.title` | Solar Field Assistant | സോളാർ ഫീൽഡ് സഹായി |
| 2 | `dashboard.greeting` | Good morning, {{name}} | ഗുഡ് മോർണിംഗ്, {{name}} |
| 3 | `dashboard.today_generation` | Today's energy output: {{kwh}} kWh | ഇന്നത്തെ ഊർജ്ജം: {{kwh}} kWh |
| 4 | `settings.language` | Language | ഭാഷ |

## Templates (line by line; the line pairing is approximate when the sentence count differs)

### Template: Weekly solar health report (markdown)

| # | English | Translation |
|---|---|---|
| 1 | # Weekly Solar Health Report — {{site_name}} | # ആഴ്ചയിലെ സൗര ആരോഗ്യ റിപ്പോർട്ട് — {{site_name}} |
| 2 | **Week:** {{week_start}} to {{week_end}} | **Week:** {{week_start}} to {{week_end}} |
| 3 | **Prepared for:** {{customer_name}} | **ഉപഭോക്താവ്:** {{customer_name}} |
| 4 | ## Summary | ## ചുരുക്കം |
| 5 | Your solar site produced **{{energy_kwh}} kWh** this week, which is **{{performance_pct}}%** of the expected energy output. | ഈ ആഴ്ച നിങ്ങളുടെ സോളാർ സൈറ്റ് **{{energy_kwh}} kWh** ഉത്പാദിപ്പിച്ചു, ഇത് പ്രതീക്ഷിച്ച ഊർജ്ജ ഉത്പാദനത്തിന്റെ **{{performance_pct}}%** ആണ്. |
| 6 | You saved **{{savings}}** on electricity and avoided **{{co2_tonnes}} tonnes** of CO₂. | നിങ്ങൾ വൈദ്യുതി ചെലവിൽ **{{savings}}** ലാഭിക്കുകയും **{{co2_tonnes}} ടൺ** CO₂ പുറന്തള്ളൽ ഒഴിവാക്കുകയും ചെയ്തു. |
| 7 | ## Issues found | ## പ്രശ്നങ്ങൾ കണ്ടുപിടിക്കപ്പെട്ടിരിക്കുന്നു |
| 8 | \| Issue \| Estimated loss \| Status \| | \| വിഷയം \| കണക്കാക്കിയ നഷ്ടം \| അവസ്ഥ \| |
| 9 | \|---\|---\|---\| | \|---\|---\|---\| |
| 10 | \| Dust on the panels \| {{soiling_loss_kwh}} kWh \| Cleaning scheduled \| | \| പാനലുകളിൽ പൊടി \| {{soiling_loss_kwh}} kWh \| വൃത്തിയാക്കൽ ഷെഡ്യൂൾ ചെയ്തു \| |
| 11 | \| Inverter {{inverter_id}} offline for {{downtime_hours}} hours \| {{inverter_loss_kwh}} kWh \| Resolved \| | \| ഇൻവെർട്ടർ {{inverter_id}} {{downtime_hours}} മണിക്കൂർ ഓഫ്‌ലൈനായിരുന്നു \| {{inverter_loss_kwh}} kWh \| പരിഹരിച്ചിരിക്കുന്നു \| |
| 12 | ## Recommended actions | ## ശുപാർശ ചെയ്ത പ്രവൃത്തികൾ |
| 13 | 1. Clean the panels before {{cleaning_date}} to recover lost energy output. | 1. നഷ്ടപ്പെട്ട ഊർജ്ജ ഉത്പാദനം വീണ്ടെടുക്കാൻ {{cleaning_date}}-ന് മുമ്പ് പാനലുകൾ വൃത്തിയാക്കുക. |
| 14 | 2. Keep the area around the inverter dry and ventilated. | 2. ഇൻവർട്ടറിനു ചുറ്റും ഉള്ള സ്ഥലം വൃത്തിയും വായുസഞ്ചാരവുമുള്ളതായി സൂക്ഷിക്കുക. |
| 15 | *This report was generated automatically. Contact your service provider for questions about your annual maintenance contract.* | *ഈ റിപ്പോർട്ട് സ്വയം ഉണ്ടായതാണ്. നിങ്ങളുടെ വാർഷിക പരിപാലന കരാർ സംബന്ധിച്ച ചോദ്യങ്ങൾക്ക് നിങ്ങളുടെ സേവന ദാതാവിനോട് ബന്ധപ്പെടുക.* |

### Template: Maintenance quote (html)

| # | English | Translation |
|---|---|---|
| 1 | Maintenance Quote | മെയിന്റനൻസ് ക്വട്ടേഷൻ |
| 2 | Dear {{customer_name}}, | പ്രിയപ്പെട്ട {{customer_name}}, |
| 3 | Thank you for choosing us. Below is the quote for | ഞങ്ങളെ തിരഞ്ഞെടുത്തതിനു നന്ദി. |
| 4 | {{service_type}} | {{site_name}} |
| 5 | at | -ലെ |
| 6 | {{site_name}} | {{service_type}} |
| 7 | ({{capacity_kwp}} kWp). | -നുള്ള ക്വട്ടേഷൻ താഴെ നൽകുന്നു ({{capacity_kwp}} kWp). |
| 8 | Item | ഇനം |
| 9 | Quantity | അളവ് |
| 10 | Price | വില |
| 11 | Panel cleaning | പാളി വൃത്തിയാക്കുക |
| 12 | {{panel_count}} panels | {{panel_count}} പാളികൾ |
| 13 | {{cleaning_price}} | {{cleaning_price}} |
| 14 | Inverter inspection | ഇൻവർട്ടർ പരിശോധന |
| 15 | 1 | 1 |
| 16 | {{inspection_price}} | {{inspection_price}} |
| 17 | Total | മൊത്തം |
| 18 | {{total_price}} | {{total_price}} |
| 19 | This quote is valid until {{valid_until}}. Reply to this message to accept. | ഈ ക്വട്ടേഷൻ {{valid_until}} വരെ സാധുവാണ്. അംഗീകരിക്കാൻ ഈ സന്ദേശത്തിന് മറുപടി നൽകുക. |

### Template: Service request form (form)

| # | English | Translation |
|---|---|---|
| 1 | Report a problem with your solar system | നിങ്ങളുടെ സോളാർ സിസ്റ്റത്തിലെ ഒരു പ്രശ്നം റിപ്പോർട്ട് ചെയ്യുക |
| 2 | Your name | നിങ്ങളുടെ പേര് |
| 3 | Site ID | സൈറ്റിന്റെ ഐഡി |
| 4 | What is the problem? | എന്താ പ്രശ്നം? |
| 5 | Low energy output | കുറഞ്ഞ ഊർജ്ജ ഉത്പാദനം |
| 6 | Inverter shows an error | ഇൻവെർട്ടർ ഒരു പിശക് കാണിക്കുന്നു |
| 7 | Physical damage to panels | പാനലുകൾക്ക് കേടുപാട് |
| 8 | Other | മറ്റുള്ളവ |
| 9 | Describe the problem | പ്രശ്നം വിശദമാക്കുക |
| 10 | Send request | ആവശ്യം അയയ്ക്കുക |

