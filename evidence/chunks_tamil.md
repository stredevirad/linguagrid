# Chunk mode and Tamil (I5)

`scripts/chunk_demo.py`, 2026-12-13 11:32, warm model, uncached. Input: the kit's `optional_chunks.json` (6 fragments, 400 ms apart, battery_management context, protected terms 125.4 kWh / -2.5 kW / INV-03).

| lang | segments | time to first segment (fed back to back) | first segment ready with 400 ms gaps | errors | output |
|---|---|---|---|---|---|
| ml | 3 (after fragments [3, 5, 6]) | 146.3 ms | 945.2 ms | 0 | INV-03 ഇന്ന് 125.4 kWh കയറ്റുമതി ചെയ്തു. മീറ്റർ -2.5 kW കാണിച്ചു. വൈദ്യുത തകരാർ പരിഹരിക്കപ്പെടുന്നതുവരെ പുനരാരംഭിക്കരുത്. |
| hi | 3 (after fragments [3, 5, 6]) | 149.0 ms | 948.4 ms | 0 | INV-03 ने आज 125.4 kWh का निर्यात किया। मीटर ने -2.5 kW दिखाया। जब तक बिजली की खराबी का समाधान नहीं हो जाता तब तक फिर से शुरू न करें। |
| ta | 3 (after fragments [3, 5, 6]) | 139.8 ms | 939.4 ms | 0 | INV-03 இன்று 125.4 kWhஐ ஏற்றுமதி செய்தது. அந்த மீட்டர் -2.5 kWஐக் காட்டியது. பிழை தீர்க்கப்படும் வரை மீண்டும் தொடங்க வேண்டாம். |

## Tamil both directions (solar context)

| direction | source | output | warnings |
|---|---|---|---|
| en->ta | Do not export power to the grid unless the battery is above 20%. | மின்கலன் 20% க்கு மேல் இருந்தால் தவிர மின் தொகுப்புக்கு மின்சாரத்தை ஏற்றுமதி செய்ய வேண்டாம். | none |
| en->ta | The string is damaged. Inspect it before continuing. | பி. வி. ஸ்ட்ரிங் சேதமடைந்தது. தொடர்வதற்கு முன் அதை ஆய்வு செய்யுங்கள். | none |
| ta->en | இன்வெர்ட்டர் E-21 பிழையைக் காட்டுகிறது; 15/01/2027 அன்று ₹2,450 செலுத்தவும். | The inverter displays the E-21 error. Pay ₹2,450 on 15/01/2027. | none |

Removing the ta pack leaves ml and hi working and gives a clear `pack_missing` for ta (tests/test_i5_chunks_tamil.py::test_removing_tamil_does_not_touch_malayalam_or_hindi).
