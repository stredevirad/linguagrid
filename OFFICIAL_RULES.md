# Official rules from the organisers

These win over CLAUDE.md where they differ. Sources: `Guidelines.docx` (repo root, "Hardware & compute guidelines",
converted verbatim below), the Challenge 1 application-form text and the organisers' 12 Dec announcement.
Detailed submission guidelines arrive at the hackathon start (13 Dec 2026, 08:30 IST): paste them at the bottom.

---------------------------------------------------------------------------------------------------------------------
## A. Hardware & compute guidelines (verbatim from Guidelines.docx)

Hardware & compute guidelines
For participants in both online developer challenge tracks
You do not need a high-end laptop, a dedicated GPU or paid AI services to participate. The challenge rewards your engineering approach, not the computing power you own.
## 1. What you need to participate
- Access to a laptop or desktop computer with a modern web browser.
- Internet access for online participation, initial downloads and submission.
- For the voice track, access to a microphone (a built-in microphone or headset is sufficient).
An older or lower-specification laptop is welcome. There is no prescribed processor generation, minimum RAM cutoff or GPU requirement for registration. If you have 8 GB RAM, local experimentation with compact models is generally a reasonable starting point; 16 GB may make development more comfortable. These are suggestions, not eligibility criteria.
## 2. Using a lightweight laptop
If your computer struggles to load or train models locally, you may use free third-party computing environments for coding, model experimentation, fine-tuning, conversion and testing. You can then export your model and submit a reproducible offline application for evaluation on the common judging hardware.
## 3. Free development resources
Google Colab — Browser-based Python notebooks with free CPU and limited GPU access when available. Open platform
Kaggle Notebooks — Preconfigured notebooks for model development, training, conversion and benchmarking, with quota-based accelerator access. Open platform
GitHub Codespaces — Browser-based coding environment for developers who prefer not to install a full local toolchain; personal accounts include limited free usage. Open platform
Free usage is subject to provider quotas, eligibility and availability. Check access before the event, save your work regularly and stay within free limits. No paid subscription is required to compete.
## 4. Fine-tuning is optional
You may use pretrained models and improve results through glossaries, translation memory, placeholder protection, vocabulary prompting, pronunciation rules, preprocessing or model optimization. Training from scratch is not expected. Fine-tuning earns credit only when it delivers measurable improvements; access to GPU resources is not a judging criterion. If you use fine-tuning, include the fine-tuning code (scripts or notebooks) with your submission so the approach can be reproduced.
## 5. Development versus final inference
Download models and runtime assets in advance. The submitted application must work after external network access is disabled. A local static file server is allowed, but it must not execute AI inference. Models, voice assets and dependencies must permit the intended commercial use and redistribution.
Build with the resources you have. Demonstrate what your solution can do.
| During development — permitted — Cloud notebooks, remote coding environments, GPU training, model conversion and evaluation. | Final solution — required — All translation, speech recognition and synthesis run on the local device. No remote inference, proprietary AI engines or paid inference APIs. |

---------------------------------------------------------------------------------------------------------------------
## B. Challenge text and announcement (summary, from OVERNIGHT_PLAN.md section 1)

### 1a. Challenge 1 (application form, Dec 2026)
Open-source, OFFLINE multilingual translation engine for English, Hindi, Malayalam, Tamil, Arabic, Swahili.
Intelligent localization of application interfaces, chatbot conversations, static content and structured templates
(forms, reports, proposals): customize, translate, preserve formatting, save reusable templates. On-device AI only,
no paid APIs or cloud inference, potential integration into Android and iOS apps (React Native).

### 1b. "Hardware & compute guidelines" (Guidelines.docx in the repo root; also put verbatim into OFFICIAL_RULES.md)
Key binding sentences:
- "All translation, speech recognition and synthesis run on the local device. No remote inference, proprietary AI
  engines or paid inference APIs."
- "Download models and runtime assets in advance. The submitted application must work after external network access
  is disabled."
- **"A local static file server is allowed, but it must not execute AI inference."**
- **"Models, voice assets and dependencies must permit the intended commercial use and redistribution."**
- "You may use pretrained models and improve results through glossaries, translation memory, placeholder protection,
  vocabulary prompting, pronunciation rules, preprocessing or model optimization." (= exactly our approach)
- "Fine-tuning earns credit only when it delivers measurable improvements … If you use fine-tuning, include the
  fine-tuning code." (We do NOT fine-tune. We must still show measurable improvements from our pipeline.)
- "…submit a reproducible offline application for evaluation on the common judging hardware."
- 8 GB RAM is called "generally a reasonable starting point", 16 GB "more comfortable" — suggestions, not cutoffs.

### 1c. Organiser announcement, 12 Dec
AI coding tools are encouraged without restriction. "Participants are responsible for understanding, validating and
ensuring the quality of their final implementation." "The technical constraints specified in the respective problem
statements, including offline inference and open-source model requirements, continue to apply."
Hackathon starts 13 Dec 08:30; submission guidelines and other details are shared then.

---------------------------------------------------------------------------------------------------------------------
## C. Submission guidelines (13 Dec, 08:30) 

(paste here when published)
