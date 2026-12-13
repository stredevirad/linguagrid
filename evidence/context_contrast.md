# Context ON vs OFF (engine/api.translate, real IndicTrans2 200M, no translation memory)

Back-translation (xx -> en with the same engine) is shown only so a non-speaker can see which sense was chosen; it is not part of the output.

## The string is damaged. Inspect it before continuing.
### en -> ml
| context | sent to the model | output | back to English | notes |
|---|---|---|---|---|
| no context | The string is damaged. Inspect it before continuing. | സ്ട്രിങ്ങിന് കേടുപാടുകൾ സംഭവിച്ചിട്ടുണ്ട്. തുടരുന്നതിന് മുമ്പ് അത് പരിശോധിക്കുക. | There has been damage to the string. Check it out before you continue. | ambiguous_term |
| solar | The PV string is damaged. Inspect it before continuing. | പി. വി. സ്ട്രിങ്ങിന് കേടുപാടുകൾ സംഭവിച്ചിട്ടുണ്ട്. തുടരുന്നതിന് മുമ്പ് അത് പരിശോധിക്കുക. | There has been damage to the P.V. string. Check it out before you continue. | - |
| general + sewing hint | The thread is damaged. Inspect it before continuing. | നൂലിന് കേടുപാടുകൾ സംഭവിച്ചു. തുടരുന്നതിന് മുമ്പ് അത് പരിശോധിക്കുക. | There was damage to the thread. Check it out before you continue. | - |
| general | The string is damaged. Inspect it before continuing. | സ്ട്രിങ്ങിന് കേടുപാടുകൾ സംഭവിച്ചിട്ടുണ്ട്. തുടരുന്നതിന് മുമ്പ് അത് പരിശോധിക്കുക. | There has been damage to the string. Check it out before you continue. | ambiguous_term |

### en -> hi
| context | sent to the model | output | back to English | notes |
|---|---|---|---|---|
| no context | The string is damaged. Inspect it before continuing. | डोरी क्षतिग्रस्त हो गई है। आगे बढ़ने से पहले इसका निरीक्षण करें। | The rope has been damaged. Check it out before you go any further. | ambiguous_term |
| solar | The PV string is damaged. Inspect it before continuing. | पी. वी. स्ट्रिंग क्षतिग्रस्त हो गई है। आगे बढ़ने से पहले इसका निरीक्षण करें। | The P.V. string has been damaged. Check it out before you go any further. | - |
| general + sewing hint | The thread is damaged. Inspect it before continuing. | धागा क्षतिग्रस्त हो गया है। आगे बढ़ने से पहले इसका निरीक्षण करें। | The thread has been damaged. Check it out before you go any further. | - |
| general | The string is damaged. Inspect it before continuing. | डोरी क्षतिग्रस्त हो गई है। आगे बढ़ने से पहले इसका निरीक्षण करें। | The rope has been damaged. Check it out before you go any further. | ambiguous_term |

### en -> ta
| context | sent to the model | output | back to English | notes |
|---|---|---|---|---|
| no context | The string is damaged. Inspect it before continuing. | சரம் சேதமடைந்தது. தொடர்வதற்கு முன் அதை ஆய்வு செய்யுங்கள். | The string was damaged. Check it out before you go on. | ambiguous_term |
| solar | The PV string is damaged. Inspect it before continuing. | பி. வி. ஸ்ட்ரிங் சேதமடைந்தது. தொடர்வதற்கு முன் அதை ஆய்வு செய்யுங்கள். | The P.V. string was damaged. Check it out before you go on. | - |
| general + sewing hint | The thread is damaged. Inspect it before continuing. | நூல் சேதமடைந்தது. தொடர்வதற்கு முன் அதை ஆய்வு செய்யுங்கள். | The thread was damaged. Check it out before you go on. | - |
| general | The string is damaged. Inspect it before continuing. | சரம் சேதமடைந்தது. தொடர்வதற்கு முன் அதை ஆய்வு செய்யுங்கள். | The string was damaged. Check it out before you go on. | ambiguous_term |

## The charge is too high.
### en -> ml
| context | sent to the model | output | back to English | notes |
|---|---|---|---|---|
| no context | The charge is too high. | ചാർജ് വളരെ കൂടുതലാണ്. | The charge is a lot of money. | ambiguous_term |
| battery | The battery charge level is too high. | ബാറ്ററി ചാർജ് ലെവൽ വളരെ ഉയർന്നതാണ്. | The battery charge level is very high. | - |
| billing | The fee is too high. | ഫീസ് വളരെ കൂടുതലാണ്. | The fee is very high. | direction_unverified |

### en -> hi
| context | sent to the model | output | back to English | notes |
|---|---|---|---|---|
| no context | The charge is too high. | शुल्क बहुत अधिक है। | The fees are exorbitant | direction_unverified; ambiguous_term |
| battery | The battery charge level is too high. | बैटरी चार्ज का स्तर बहुत अधिक है। | The level of battery charge is very high. | - |
| billing | The fee is too high. | शुल्क बहुत अधिक है। | The fees are exorbitant | direction_unverified |

### en -> ta
| context | sent to the model | output | back to English | notes |
|---|---|---|---|---|
| no context | The charge is too high. | கட்டணம் மிக அதிகமாக உள்ளது. | The cost is very high. | direction_unverified; ambiguous_term |
| battery | The battery charge level is too high. | இதன் பேட்டரி சார்ஜ் அளவு மிக அதிகமாக உள்ளது. | The battery has a very high charge. | - |
| billing | The fee is too high. | கட்டணம் மிக அதிகமாக உள்ளது. | The cost is very high. | direction_unverified |

## The plant stopped operating.
### en -> ml
| context | sent to the model | output | back to English | notes |
|---|---|---|---|---|
| no context | The plant stopped operating. | പ്ലാന്റ് പ്രവർത്തനം നിർത്തി. | The plant has been shut down. | ambiguous_term |
| solar | The solar power plant stopped operating. | സോളാർ പവർ പ്ലാന്റ് പ്രവർത്തനം നിർത്തി. | The solar power plant has stopped working. | - |

### en -> hi
| context | sent to the model | output | back to English | notes |
|---|---|---|---|---|
| no context | The plant stopped operating. | संयंत्र ने काम करना बंद कर दिया। | The plant has stopped working. | ambiguous_term |
| solar | The solar power plant stopped operating. | सौर ऊर्जा संयंत्र ने काम करना बंद कर दिया। | The solar power plant stopped working. | - |

### en -> ta
| context | sent to the model | output | back to English | notes |
|---|---|---|---|---|
| no context | The plant stopped operating. | ஆலை செயல்படுவதை நிறுத்தியது. | The plant ceased to be in operation. | ambiguous_term |
| solar | The solar power plant stopped operating. | சூரிய மின்சக்தி நிலையம் செயல்படுவதை நிறுத்தியது. | The solar power plant has stopped working. | - |

## Grid export was 125.4 kWh.
### en -> ml
| context | sent to the model | output | back to English | notes |
|---|---|---|---|---|
| no context | Grid export was 125.4 kWh. | ഗ്രിഡ് കയറ്റുമതി 125.4 kWh ആയിരുന്നു. | The grid export was 125.4 kWhZ. | ambiguous_term |
| solar | Export of electricity to the grid was 125.4 kWh. | ഗ്രിഡിലേക്കുള്ള വൈദ്യുതി കയറ്റുമതി 125.4 kWh ആയിരുന്നു. | The electricity export to the grid was 125.4 kWhZ. | - |

### en -> hi
| context | sent to the model | output | back to English | notes |
|---|---|---|---|---|
| no context | Grid export was 125.4 kWh. | ग्रिड निर्यात 125.4 kWh था। | The grid export was 125.4 kWhZ. | ambiguous_term |
| solar | Export of electricity to the grid was 125.4 kWh. | ग्रिड में बिजली का निर्यात 125.4 kWh था। | The export of electricity to the grid was 125.4 kWh. | - |

### en -> ta
| context | sent to the model | output | back to English | notes |
|---|---|---|---|---|
| no context | Grid export was 125.4 kWh. | கிரிட் ஏற்றுமதி 125.4 kWh ஆக இருந்தது. | The grid export was 125.4 kWhZ. | ambiguous_term |
| solar | Export of electricity to the grid was 125.4 kWh. | மின் தொகுப்புக்கு மின்சார ஏற்றுமதி 125.4 kWh ஆக இருந்தது. | The power export to the grid was 125.4 kWhZ. | - |

## Do not restart until the fault is resolved.
### en -> ml
| context | sent to the model | output | back to English | notes |
|---|---|---|---|---|
| no context | Do not restart until the fault is resolved. | പിഴവ് പരിഹരിക്കപ്പെടുന്നതുവരെ പുനരാരംഭിക്കരുത്. | Do not restart until the error has been resolved. | - |
| solar | Do not restart until the fault is resolved. | പിഴവ് പരിഹരിക്കപ്പെടുന്നതുവരെ പുനരാരംഭിക്കരുത്. | Do not restart until the error has been resolved. | - |

### en -> hi
| context | sent to the model | output | back to English | notes |
|---|---|---|---|---|
| no context | Do not restart until the fault is resolved. | जब तक गलती का समाधान नहीं हो जाता तब तक फिर से शुरू न करें। | Do not start again until the error has been resolved. | - |
| solar | Do not restart until the fault is resolved. | जब तक गलती का समाधान नहीं हो जाता तब तक फिर से शुरू न करें। | Do not start again until the error has been resolved. | - |

### en -> ta
| context | sent to the model | output | back to English | notes |
|---|---|---|---|---|
| no context | Do not restart until the fault is resolved. | பிழை தீர்க்கப்படும் வரை மீண்டும் தொடங்க வேண்டாம். | Don't start again until the error is resolved. | - |
| solar | Do not restart until the fault is resolved. | பிழை தீர்க்கப்படும் வரை மீண்டும் தொடங்க வேண்டாம். | Don't start again until the error is resolved. | - |

## Generation dropped today.
### en -> ml
| context | sent to the model | output | back to English | notes |
|---|---|---|---|---|
| no context | Generation dropped today. | തലമുറ ഇന്ന് താഴ്ന്നു. | The generation has gone down today. | ambiguous_term |
| solar | Electricity generation dropped today. | ഇന്ന് വൈദ്യുതി ഉൽപ്പാദനം കുറഞ്ഞു. | The power generation has come down today. | - |
| general | Generation dropped today. | തലമുറ ഇന്ന് താഴ്ന്നു. | The generation has gone down today. | ambiguous_term |

### en -> hi
| context | sent to the model | output | back to English | notes |
|---|---|---|---|---|
| no context | Generation dropped today. | आज पीढ़ी गिर गई। | Today, the generation has fallen apart. | ambiguous_term |
| solar | Electricity generation dropped today. | आज बिजली उत्पादन में गिरावट आई। | There was a decline in electricity production today. | - |
| general | Generation dropped today. | आज पीढ़ी गिर गई। | Today, the generation has fallen apart. | ambiguous_term |

### en -> ta
| context | sent to the model | output | back to English | notes |
|---|---|---|---|---|
| no context | Generation dropped today. | தலைமுறை இன்று குறைந்தது. | The generation is at its lowest today. | ambiguous_term |
| solar | Electricity generation dropped today. | இன்று மின் உற்பத்தி குறைந்தது. | Power generation went down today. | - |
| general | Generation dropped today. | தலைமுறை இன்று குறைந்தது. | The generation is at its lowest today. | ambiguous_term |

