# Native-speaker check: the 20 least certain translations (Malayalam first)

Written 13 Dec 2026 from the current packs. None of these was checked by a native speaker: `draft` = engine output; `ai-reviewed` = changed or kept after an AI back-translation review, which cannot judge naturalness. Format: English → current translation → file:line, then the question. To fix one: edit the file (or the Packs tab), set its `reviewStatus` to `approved`, run `scripts/build_packs.py` and re-import the pack.

1. **ml** · curtailment → ഉൽപ്പാദന നിയന്ത്രണം → `packs/ml/glossary.json:178`  
   draft; is ഉൽപ്പാദന നിയന്ത്രണം the word an O&M engineer would use?
2. **ml** · preventive maintenance → പ്രിവന്റീവ് മെയിന്റനൻസ് (തകരാറുകൾ തടയാനുള്ള പതിവ് പരിപാലനം) → `packs/ml/glossary.json:290`  
   draft; a loanword with a gloss in brackets - too long for a label?
3. **ml** · soiling → പാനലുകളിലെ പൊടിയും അഴുക്കും → `packs/ml/glossary.json:162`  
   the model first gave മണ്ണ് ("soil"); replaced by a description - natural?
4. **ml** · temperature derating → ചൂട് കാരണമുള്ള ഉൽപ്പാദനക്കുറവ് → `packs/ml/glossary.json:258`  
   the model first gave "temperature decreasing"; replaced - natural?
5. **ml** · irradiance → സൗരവികിരണ തീവ്രത → `packs/ml/glossary.json:194`  
   coined-sounding; check against KSEB / ANERT usage
6. **ml** · reactive maintenance → തകരാർ വന്ന ശേഷമുള്ള അറ്റകുറ്റപ്പണി → `packs/ml/glossary.json:306`  
   descriptive phrase written by the AI review
7. **ml** · grid import → ഗ്രിഡിൽ നിന്നുള്ള വൈദ്യുതി ഇറക്കുമതി → `packs/ml/glossary.json:40`  
   check case ending and whether ഇറക്കുമതി (import of goods) is used for electricity
8. **ml** · grid export → ഗ്രിഡിലേക്കുള്ള വൈദ്യുതി കയറ്റുമതി → `packs/ml/glossary.json:56`  
   same question for കയറ്റുമതി
9. **ml** · generation loss → വൈദ്യുതി ഉൽപ്പാദന നഷ്ടം → `packs/ml/glossary.json:422`  
   descriptive; check
10. **ml** · solar string → സോളാർ സ്ട്രിംഗ് → `packs/ml/glossary.json:24`  
   the context rule outputs പി. വി. സ്ട്രിങ് while the glossary says സ്ട്രിംഗ് - pick one spelling
11. **ml** · discount → ഡിസ്കൌണ്ട് → `packs/ml/glossary.json:470`  
   spelled with the old au-length sign ൌ; modern spelling is ഡിസ്കൗണ്ട്?
12. **ml** · ground mounted (mountingType) → നിലത്ത് സ്ഥാപിച്ചത് → `packs/ml/categories.json:11`  
   AI-reviewed by back-translation only
13. **ml** · half-yearly (serviceFrequency) → ആറ് മാസത്തിലൊരിക്കൽ → `packs/ml/categories.json:16`  
   AI-reviewed by back-translation only
14. **hi** · curtailment → उत्पादन सीमित करना (कर्टेलमेंट) → `packs/hi/glossary.json:178`  
   draft; transliteration in brackets - keep?
15. **hi** · preventive maintenance → निवारक रखरखाव → `packs/hi/glossary.json:290`  
   formal Sanskritised term - would a technician say प्रिवेंटिव मेंटेनेंस?
16. **hi** · reactive maintenance → खराबी के बाद मरम्मत → `packs/hi/glossary.json:306`  
   the model first gave प्रतिक्रियाशील रखरखाव (literal "reactive"); replaced - natural?
17. **hi** · temperature derating → गर्मी के कारण उत्पादन में कमी → `packs/hi/glossary.json:258`  
   the model first gave तापमान में गिरावट ("fall in temperature"); replaced - natural?
18. **hi** · soiling → पैनलों पर धूल और गंदगी → `packs/hi/glossary.json:162`  
   the model first gave मिट्टी ("soil"); replaced by a description - natural?
19. **hi** · unit price → इकाई मूल्य → `packs/hi/glossary.json:454`  
   इकाई मूल्य is formal; प्रति यूनिट कीमत more common on invoices?
20. **hi** · solar string → पी. वी. स्ट्रिंग → `packs/hi/glossary.json:24`  
   glossary and context both use पी. वी. स्ट्रिंग (with dots) - acceptable?
