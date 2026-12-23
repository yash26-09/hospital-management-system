"""Marathi and Hindi labels for the forms.

One glossary keyed by the English label, applied to every seeded schema by
`localize()`. A new form written in English picks up its translations for free;
a label the glossary does not know simply stays English, which is the intended
fallback rather than a bug.

TWO RULES
---------
1. **Clinical abbreviations are not translated.** B.P., L.M.P., E.D.D., C.V.S.,
   R.S., P/A, P/V, H.P.E., Apgar, Rh and the rest are what clinicians write and
   say in all three languages. Transliterating them would make the form harder
   to read, not easier.
2. **Consent and undertaking bodies are never auto-translated.** `consent_text`
   and `static_text` are skipped entirely. Those are legal wording a patient
   signs against; the printed language is authoritative and a translated copy
   would be a different document. They render in whatever language they were
   entered.

The clinic should have a Marathi/Hindi speaker read these through before the
forms are used on real patients.
"""

from __future__ import annotations

from typing import Any

#: English label -> (Marathi, Hindi)
GLOSSARY: dict[str, tuple[str, str]] = {
    # --- identity -------------------------------------------------------
    "Name": ("नांव", "नाम"),
    "Full name": ("संपूर्ण नांव", "पूरा नाम"),
    "Surname": ("आडनांव", "उपनाम"),
    "First name": ("पहिले नांव", "पहला नाम"),
    "Middle name": ("मधले नांव", "मध्य नाम"),
    "Father's / Husband's name": ("वडिलांचे / पतीचे नांव", "पिता / पति का नाम"),
    "Age": ("वय", "आयु"),
    "Sex": ("लिंग", "लिंग"),
    "Address": ("पत्ता", "पता"),
    "Occupation": ("व्यवसाय", "व्यवसाय"),
    "Religion": ("धर्म", "धर्म"),
    "Mobile": ("मोबाईल", "मोबाइल"),
    "Mobile no.": ("मोबाईल नं.", "मोबाइल नं."),
    "Ph. (Res.)": ("फोन (घर)", "फोन (घर)"),
    "Ph. (Office)": ("फोन (कार्यालय)", "फोन (कार्यालय)"),
    "Date": ("दिनांक", "दिनांक"),
    "Time": ("वेळ", "समय"),
    "Relation": ("नाते", "संबंध"),
    "Relation to patient": ("रुग्णाशी नाते", "रोगी से संबंध"),
    "Next of kin": ("जवळचे नातेवाईक", "निकटतम संबंधी"),
    "Signature": ("स्वाक्षरी", "हस्ताक्षर"),
    "Witness": ("साक्षीदार", "गवाह"),
    "Blood group": ("रक्तगट", "रक्त समूह"),
    "Wt.": ("वजन", "वज़न"),
    "Weight": ("वजन", "वज़न"),
    "Height": ("उंची", "ऊंचाई"),
    # --- visit / admission ----------------------------------------------
    "Case paper no.": ("केस पेपर क्र.", "केस पेपर सं."),
    "Registration": ("नोंदणी", "पंजीकरण"),
    "Registered": ("नोंदणीकृत", "पंजीकृत"),
    "Unregistered": ("नोंदणी नसलेला", "अपंजीकृत"),
    "Room no.": ("खोली क्र.", "कमरा सं."),
    "Ward": ("वॉर्ड", "वार्ड"),
    "Bed no.": ("बेड क्र.", "बेड सं."),
    "Bill no.": ("बिल क्र.", "बिल सं."),
    "Indoor no.": ("इनडोअर क्र.", "इनडोर सं."),
    "Admission date": ("दाखल दिनांक", "भर्ती दिनांक"),
    "Admission hour": ("दाखल केल्याची वेळ", "भर्ती का समय"),
    "Discharge date": ("सोडल्याचा दिनांक", "छुट्टी का दिनांक"),
    "Discharge hour": ("सोडल्याची वेळ", "छुट्टी का समय"),
    "Outcome": ("परिणाम", "परिणाम"),
    "Condition on discharge": ("सोडतानाची स्थिती", "छुट्टी के समय स्थिति"),
    "Cured": ("संपूर्ण बरा झाला", "पूर्ण स्वस्थ"),
    "Relieved": ("सुधारणा झाली", "सुधार हुआ"),
    "Unrelieved": ("सुधारणा झाली नाही", "सुधार नहीं हुआ"),
    "Absconded": ("पळाला", "भाग गया"),
    "Died": ("मृत्यु पावला", "मृत्यु हुई"),
    "Discharged": ("सोडले", "छुट्टी दी"),
    "Transferred": ("स्थलांतरित", "स्थानांतरित"),
    "Expired": ("मृत्यु", "मृत्यु"),
    "Referred by": ("कोणी पाठविले", "किसने भेजा"),
    # --- history & examination -------------------------------------------
    "C.O. (complaints of)": ("तक्रारी", "शिकायतें"),
    "Chief complaint": ("मुख्य तक्रार", "मुख्य शिकायत"),
    "Final diagnosis": ("अंतिम निदान", "अंतिम निदान"),
    "Provisional diagnosis": ("प्राथमिक निदान", "प्रारंभिक निदान"),
    "Allergies": ("अ‍ॅलर्जी", "एलर्जी"),
    "Surgical history": ("शस्त्रक्रिया इतिहास", "शल्यक्रिया इतिहास"),
    "Past history": ("पूर्वीचा इतिहास", "पिछला इतिहास"),
    "Personal history": ("वैयक्तिक इतिहास", "व्यक्तिगत इतिहास"),
    "Family history": ("कौटुंबिक इतिहास", "पारिवारिक इतिहास"),
    "High risk factors": ("अधिक धोक्याचे घटक", "उच्च जोखिम कारक"),
    "Medical history & present medication (if any)": (
        "वैद्यकीय इतिहास व सध्याची औषधे (असल्यास)",
        "चिकित्सा इतिहास व वर्तमान दवाएँ (यदि हों)",
    ),
    "Diabetes": ("मधुमेह", "मधुमेह"),
    "Hypertension": ("उच्च रक्तदाब", "उच्च रक्तचाप"),
    "Tuberculosis": ("क्षयरोग", "तपेदिक"),
    "Hepatitis": ("कावीळ", "हेपेटाइटिस"),
    "Asthma": ("दमा", "दमा"),
    "Thyroid": ("थायरॉईड", "थायरॉइड"),
    "Heart disease": ("हृदयरोग", "हृदय रोग"),
    "Smoking": ("धूम्रपान", "धूम्रपान"),
    "Tobacco": ("तंबाखू", "तंबाकू"),
    "Alcohol": ("मद्यपान", "मद्यपान"),
    "Any other": ("इतर काही", "अन्य कोई"),
    "Pulse": ("नाडी", "नाड़ी"),
    "Temp": ("तापमान", "तापमान"),
    "Resp.": ("श्वसन", "श्वसन"),
    "O2 saturation": ("ऑक्सिजन पातळी", "ऑक्सीजन स्तर"),
    "Oedema": ("सूज", "सूजन"),
    "Jaundice": ("कावीळ", "पीलिया"),
    "Anaemia / pallor": ("रक्तक्षय / फिकटपणा", "रक्ताल्पता / पीलापन"),
    "Urine albumin": ("लघवीतील अल्ब्युमिन", "मूत्र एल्ब्युमिन"),
    "Investigations": ("तपासण्या", "जाँचें"),
    "USG reports": ("सोनोग्राफी अहवाल", "सोनोग्राफी रिपोर्ट"),
    "Urine": ("लघवी", "मूत्र"),
    "General condition": ("सर्वसाधारण स्थिती", "सामान्य स्थिति"),
    "Advice": ("सल्ला", "सलाह"),
    "Follow-up date": ("पुढील तपासणीची तारीख", "अगली जाँच की तारीख"),
    "Remarks / clinical notes": ("शेरा / वैद्यकीय नोंदी", "टिप्पणी / चिकित्सा नोट्स"),
    "Special note": ("विशेष सूचना", "विशेष सूचना"),
    # --- obstetric --------------------------------------------------------
    "Present M.H.": ("सध्याची मासिक पाळी", "वर्तमान मासिक धर्म"),
    "Past M.H.": ("पूर्वीची मासिक पाळी", "पिछला मासिक धर्म"),
    "M.H. (menstrual history)": ("मासिक पाळीचा इतिहास", "मासिक धर्म इतिहास"),
    "O/H. (obstetric history)": ("प्रसूती इतिहास", "प्रसूति इतिहास"),
    "Previous deliveries / abortions": (
        "पूर्वीच्या प्रसूती / गर्भपात",
        "पिछले प्रसव / गर्भपात",
    ),
    "Type of delivery / abortion": ("प्रसूती / गर्भपाताचा प्रकार", "प्रसव / गर्भपात का प्रकार"),
    "Sex & age of child": ("बाळाचे लिंग व वय", "बच्चे का लिंग व आयु"),
    "Place of delivery / abortion": ("प्रसूतीचे ठिकाण", "प्रसव का स्थान"),
    "Anomalies / problems if any": ("व्यंग / अडचणी असल्यास", "विकृति / समस्याएँ यदि हों"),
    "Anomalies if any": ("व्यंग असल्यास", "विकृति यदि हो"),
    "Type of labour": ("प्रसूती वेदनांचा प्रकार", "प्रसव पीड़ा का प्रकार"),
    "Spontaneous": ("नैसर्गिक", "स्वाभाविक"),
    "Details of delivery": ("प्रसूतीचा तपशील", "प्रसव का विवरण"),
    "Placenta & membranes": ("वार व पडदा", "प्लेसेंटा व झिल्ली"),
    "Condition of placenta": ("वारेची स्थिती", "प्लेसेंटा की स्थिति"),
    "Condition of membranes": ("पडद्याची स्थिती", "झिल्ली की स्थिति"),
    "Episiotomy": ("एपिसिओटॉमी", "एपिसियोटॉमी"),
    "Given": ("दिले", "दिया"),
    "Not given": ("दिले नाही", "नहीं दिया"),
    "Conducted by": ("कोणी केली", "किसने कराया"),
    "Assisted by": ("सहाय्यक", "सहायक"),
    "Pelvic assessment": ("ओटीपोटाची तपासणी", "श्रोणि जाँच"),
    "Baby": ("बाळ", "शिशु"),
    "Length": ("लांबी", "लंबाई"),
    "Immunization / remark": ("लसीकरण / शेरा", "टीकाकरण / टिप्पणी"),
    "Post delivery orders": ("प्रसूतीनंतरच्या सूचना", "प्रसव के बाद निर्देश"),
    "Uterus": ("गर्भाशय", "गर्भाशय"),
    "Contracted": ("आकुंचित", "संकुचित"),
    "Flaccid": ("शिथिल", "शिथिल"),
    # --- operation --------------------------------------------------------
    "Operations record": ("शस्त्रक्रिया नोंद", "शल्यक्रिया रिकॉर्ड"),
    "Surgeon": ("शस्त्रक्रिया करणारे डॉक्टर", "शल्य चिकित्सक"),
    "Assistant": ("सहाय्यक", "सहायक"),
    "Nurse": ("परिचारिका", "नर्स"),
    "Anaesthetist": ("भूलतज्ज्ञ", "निश्चेतक"),
    "Anaesthesia type": ("भूल प्रकार", "निश्चेतना प्रकार"),
    "Operation type": ("शस्त्रक्रिया प्रकार", "शल्यक्रिया प्रकार"),
    "Minor": ("किरकोळ", "छोटी"),
    "Major": ("मोठी", "बड़ी"),
    "Name of procedure": ("प्रक्रियेचे नांव", "प्रक्रिया का नाम"),
    "Operative notes": ("शस्त्रक्रियेच्या नोंदी", "शल्यक्रिया टिप्पणी"),
    "Time from": ("पासून वेळ", "समय से"),
    "Time to": ("पर्यंत वेळ", "समय तक"),
    # --- nursing & drugs ---------------------------------------------------
    "Nursing chart": ("नर्सिंग तक्ता", "नर्सिंग चार्ट"),
    "Observations": ("निरीक्षणे", "अवलोकन"),
    "Medication": ("औषधोपचार", "दवाएँ"),
    "Drug chart": ("औषध तक्ता", "दवा चार्ट"),
    "Drug": ("औषध", "दवा"),
    "Dose": ("मात्रा", "मात्रा"),
    "Route": ("मार्ग", "मार्ग"),
    "Intake": ("घेतलेले", "सेवन"),
    "Output": ("बाहेर पडलेले", "निकास"),
    "Prescription": ("औषधाची चिठ्ठी", "दवा पर्ची"),
    "Medicine": ("औषध", "दवा"),
    "Morning": ("सकाळ", "सुबह"),
    "Afternoon": ("दुपार", "दोपहर"),
    "Evening": ("संध्याकाळ", "शाम"),
    "Night": ("रात्री", "रात"),
    "Before / after food": ("जेवणापूर्वी / नंतर", "भोजन से पहले / बाद"),
    "Before food": ("जेवणापूर्वी", "भोजन से पहले"),
    "After food": ("जेवणानंतर", "भोजन के बाद"),
    "Qty": ("संख्या", "मात्रा"),
    # --- consent / billing --------------------------------------------------
    "Consent": ("संमती", "सहमति"),
    "Declaration": ("निवेदन", "घोषणा"),
    "Permitted use": ("परवानगी दिलेला वापर", "अनुमत उपयोग"),
    "Permission given": ("परवानगी दिली", "अनुमति दी"),
    "Medical record": ("वैद्यकीय नोंद", "चिकित्सा अभिलेख"),
    "Teaching": ("अध्यापन", "शिक्षण"),
    "Medical publication": ("वैद्यकीय प्रकाशन", "चिकित्सा प्रकाशन"),
    "Photographs / recordings": ("छायाचित्रे / चित्रीकरण", "तस्वीरें / रिकॉर्डिंग"),
    "Photographs / video": ("छायाचित्रे / व्हिडिओ", "तस्वीरें / वीडियो"),
    "Yes": ("होय", "हाँ"),
    "No": ("नाही", "नहीं"),
    "F": ("स्त्री", "महिला"),
    "M": ("पुरुष", "पुरुष"),
    "Other": ("इतर", "अन्य"),
    "Specialist medical officer": ("तज्ञ वैद्यकीय अधिकारी", "विशेषज्ञ चिकित्सा अधिकारी"),
    "Treated from": ("उपचार सुरू", "उपचार प्रारंभ"),
    "Treated to": ("उपचार समाप्त", "उपचार समाप्त"),
    "Clause responses": ("कलमांची उत्तरे", "खंडों के उत्तर"),
    # --- second pass: labels the first glossary missed --------------------
    # Abbreviations (LMP, EDD, G/P/L/A, G.E., R.S., C.V.S., P/A, P/V, F.H.S.,
    # H.P.E., P.P.H., D.O.A., Rx, B.P.) are deliberately absent - see rule 1.
    "Aadhaar - last 4 digits": ("आधार - शेवटचे ४ अंक", "आधार - अंतिम ४ अंक"),
    "O/E Pulse": ("तपासणीत नाडी", "जाँच में नाड़ी"),
    "B.P. systolic": ("रक्तदाब (वरचा)", "रक्तचाप (ऊपरी)"),
    "B.P. diastolic": ("रक्तदाब (खालचा)", "रक्तचाप (निचला)"),
    "Patho. / USG / X-ray": ("पॅथॉलॉजी / सोनोग्राफी / एक्स-रे", "पैथोलॉजी / सोनोग्राफी / एक्स-रे"),
    "Dispensed by medical store (name & address)": (
        "औषध दुकानाचे नांव व पत्ता",
        "दवा दुकान का नाम व पता",
    ),
    "Dispensing signature": ("औषध दिल्याची स्वाक्षरी", "दवा देने की हस्ताक्षर"),
    "Name & address of person / TPA office": (
        "व्यक्ती / टी.पी.ए. कार्यालयाचे नांव व पत्ता",
        "व्यक्ति / टी.पी.ए. कार्यालय का नाम व पता",
    ),
    "D.O.A. time": ("दाखल वेळ", "भर्ती समय"),
    "D.O.OP. time": ("शस्त्रक्रिया वेळ", "शल्यक्रिया समय"),
    "D.O.D. time": ("सोडल्याची वेळ", "छुट्टी का समय"),
    "Ref. doctor": ("संदर्भ डॉक्टर", "संदर्भ डॉक्टर"),
    "Under care of Dr.": ("उपचाराखाली डॉ.", "देखरेख में डॉ."),
    "E.D.D. (by dates)": ("E.D.D. (तारखेनुसार)", "E.D.D. (तिथि अनुसार)"),
    "E.D.D. (by USG)": ("E.D.D. (सोनोग्राफीनुसार)", "E.D.D. (सोनोग्राफी अनुसार)"),
    "P/A - Lie": ("P/A - बाळाची स्थिती", "P/A - शिशु की स्थिति"),
    "P/A - Presentation": ("P/A - सादरीकरण", "P/A - प्रस्तुति"),
    "P/A - Position": ("P/A - जागा", "P/A - स्थिति"),
    "Material for H.P.E.": ("H.P.E. साठी नमुना", "H.P.E. हेतु नमूना"),
    "H.P.E. lab": ("H.P.E. प्रयोगशाळा", "H.P.E. प्रयोगशाला"),
    "1st stage": ("पहिला टप्पा", "पहला चरण"),
    "2nd stage": ("दुसरा टप्पा", "दूसरा चरण"),
    "3rd stage": ("तिसरा टप्पा", "तीसरा चरण"),
    "Drugs / prophylactic oxytocic": ("औषधे / प्रतिबंधक ऑक्सिटोसिक", "दवाएँ / रोगनिरोधी ऑक्सीटोसिक"),
    "Anaesthesiologist": ("भूलतज्ज्ञ", "निश्चेतना विशेषज्ञ"),
    "Laceration": ("जखम", "चीरा"),
    "Labour analgesia": ("प्रसूती वेदनाशामक", "प्रसव दर्दनिवारक"),
    "Episiotomy suture material": ("एपिसिओटॉमी टाक्याचे साहित्य", "एपिसियोटॉमी टाँके की सामग्री"),
    "Maternal condition just before transfer to ward": (
        "वॉर्डमध्ये हलवण्यापूर्वी मातेची स्थिती",
        "वार्ड में भेजने से पूर्व माता की स्थिति",
    ),
    "Bleeding P/V": ("योनीमार्गे रक्तस्राव", "योनि से रक्तस्राव"),
    "Next of kin address": ("नातेवाईकाचा पत्ता", "संबंधी का पता"),
    "Signature / thumb impression": ("स्वाक्षरी / अंगठा", "हस्ताक्षर / अंगूठा"),
    "Includes recording of childbirth": ("प्रसूतीचे चित्रीकरण समाविष्ट", "प्रसव की रिकॉर्डिंग शामिल"),
    "Additional note for childbirth recording": (
        "प्रसूती चित्रीकरणाबाबत अतिरिक्त सूचना",
        "प्रसव रिकॉर्डिंग हेतु अतिरिक्त टिप्पणी",
    ),
    "Patient / guardian signature": ("रुग्ण / पालक स्वाक्षरी", "रोगी / अभिभावक हस्ताक्षर"),
    "Witness signature": ("साक्षीदाराची स्वाक्षरी", "गवाह के हस्ताक्षर"),
    # --- consultation folder ---------------------------------------------
    # Symptom words patients actually use are translated. Clinical terminology
    # the doctor writes (Dysphagia, Haemoptysis, Orthopnoea, S.G.O.T. ...) is
    # left in English - see rule 1.
    "Fever": ("ताप", "बुखार"),
    "Headache": ("डोकेदुखी", "सिरदर्द"),
    "Bodyache": ("अंगदुखी", "बदन दर्द"),
    "Chill": ("थंडी वाजणे", "ठंड लगना"),
    "Cramps": ("पेटके", "ऐंठन"),
    "Cough": ("खोकला", "खाँसी"),
    "Sputum": ("कफ", "बलगम"),
    "Wheezing": ("घरघर", "घरघराहट"),
    "Breathlessness": ("दम लागणे", "साँस फूलना"),
    "Pain in chest": ("छातीत दुखणे", "छाती में दर्द"),
    "Chest pain": ("छातीत दुखणे", "छाती में दर्द"),
    "Palpitation": ("धडधड", "धड़कन"),
    "Sweating": ("घाम येणे", "पसीना आना"),
    "Vomiting": ("उलटी", "उल्टी"),
    "Constipation": ("बद्धकोष्ठता", "कब्ज"),
    "Diarrhoea": ("जुलाब", "दस्त"),
    "Abdominal pain": ("पोटदुखी", "पेट दर्द"),
    "Abdominal distension": ("पोट फुगणे", "पेट फूलना"),
    "Indigestion": ("अपचन", "अपच"),
    "Weakness": ("अशक्तपणा", "कमज़ोरी"),
    "Fatigue": ("थकवा", "थकान"),
    "Vertigo": ("चक्कर", "चक्कर"),
    "Tingling": ("मुंग्या येणे", "झुनझुनी"),
    "Numbness": ("बधिरपणा", "सुन्नपन"),
    "Weight change": ("वजनात बदल", "वज़न में बदलाव"),
    "Weight loss": ("वजन कमी होणे", "वज़न घटना"),
    "Rash": ("पुरळ", "चकत्ते"),
    "Itching": ("खाज", "खुजली"),
    "Dryness": ("कोरडेपणा", "रूखापन"),
    "Lumps": ("गाठी", "गाँठें"),
    "Boils": ("गळू", "फोड़े"),
    "Pain": ("वेदना", "दर्द"),
    "Redness": ("लालसरपणा", "लालिमा"),
    "Double vision": ("दुहेरी दिसणे", "दोहरा दिखना"),
    "Cataract": ("मोतीबिंदू", "मोतियाबिंद"),
    "Glaucoma": ("काचबिंदू", "काला मोतिया"),
    "Hearing loss": ("ऐकू कमी येणे", "सुनाई कम देना"),
    "Earache": ("कान दुखणे", "कान दर्द"),
    "Discharge": ("स्राव", "स्राव"),
    "Frequent colds": ("वारंवार सर्दी", "बार-बार जुकाम"),
    "Nasal stuffiness": ("नाक चोंदणे", "नाक बंद होना"),
    "Ulcer": ("व्रण", "छाला"),
    "Throat pain": ("घसादुखी", "गले में दर्द"),
    "Goitre": ("गलगंड", "घेंघा"),
    "Nipple discharge": ("स्तनाग्रातून स्राव", "निप्पल से स्राव"),
    "Joint pain": ("सांधेदुखी", "जोड़ों का दर्द"),
    "Coldness of extremities": ("हातपाय थंड पडणे", "हाथ-पैर ठंडे पड़ना"),
    "Polyuria": ("वारंवार लघवी", "बार-बार पेशाब"),
    "Increased frequency": ("वारंवारता वाढणे", "बारंबारता बढ़ना"),
    "Tenderness": ("स्पर्शवेदना", "स्पर्श पर दर्द"),
    "Liver": ("यकृत", "यकृत"),
    "Spleen": ("प्लीहा", "तिल्ली"),
    "Prostate": ("प्रोस्टेट", "प्रोस्टेट"),
    "Operation": ("शस्त्रक्रिया", "शल्यक्रिया"),
    "Illness": ("आजार", "बीमारी"),
    "Convulsions": ("आकडी", "दौरे"),
    "Drug addiction": ("व्यसन", "नशे की लत"),
    "Kidney disease": ("मूत्रपिंड विकार", "गुर्दे का रोग"),
    "Cancer": ("कर्करोग", "कैंसर"),
    "Living child": ("जिवंत अपत्ये", "जीवित संतान"),
    "Diagnosis": ("रोग निदान", "रोग निदान"),
    "Name of operation": ("शस्त्रक्रियेचे नांव", "शल्यक्रिया का नाम"),
    "Registration no.": ("नोंदणी क्र.", "पंजीकरण सं."),
    "I.P. no.": ("आंतररुग्ण क्र.", "आंतररोगी सं."),
    "Presenting complaints & duration (C/O)": (
        "सध्याच्या तक्रारी व कालावधी",
        "वर्तमान शिकायतें व अवधि",
    ),
    "General examination": ("सर्वसाधारण तपासणी", "सामान्य जाँच"),
    "Respiration": ("श्वसन", "श्वसन"),
    "Others": ("इतर", "अन्य"),
    "Pregnancy test": ("गर्भधारणा चाचणी", "गर्भावस्था जाँच"),
    "Patient signature / thumb impression": (
        "पेशंटची सही / हाताचा अंगठा",
        "रोगी के हस्ताक्षर / अंगूठा",
    ),
    "Patient address": ("पेशंटचा पत्ता", "रोगी का पता"),
    "Witness 1": ("साक्षीदार १", "गवाह १"),
    "Witness 2": ("साक्षीदार २", "गवाह २"),
    "Witness 1 address": ("साक्षीदार १ पत्ता", "गवाह १ का पता"),
    "Witness 2 address": ("साक्षीदार २ पत्ता", "गवाह २ का पता"),
    "Witness 1 age": ("साक्षीदार १ वय", "गवाह १ की आयु"),
    "Witness 2 age": ("साक्षीदार २ वय", "गवाह २ की आयु"),
    "Explained to me by Dr.": ("मला समजावून दिले डॉ.", "मुझे समझाया डॉ."),
    "Consent given for": ("संमती दिली", "सहमति दी"),
    "I, the undersigned": ("मी, खाली सही करणार", "मैं, अधोहस्ताक्षरी"),
}

#: Form titles, kept separate because they are whole names rather than labels.
TITLE_GLOSSARY: dict[str, tuple[str, str]] = {
    "OPD Case Paper": ("बाह्यरुग्ण केस पेपर", "बाह्यरोगी केस पेपर"),
    "IPD Admission Case Paper": ("आंतररुग्ण केस पेपर", "आंतररोगी केस पेपर"),
    "Discharge Card & Appendices": ("डिस्चार्ज कार्ड व परिशिष्टे", "डिस्चार्ज कार्ड व परिशिष्ट"),
    "Photography & Audio-Visual Recording Consent": (
        "छायाचित्रण व ध्वनिचित्रमुद्रण संमती",
        "फोटोग्राफी व ऑडियो-वीडियो रिकॉर्डिंग सहमति",
    ),
    "Patient details": ("रुग्णाची माहिती", "रोगी की जानकारी"),
    "Husband's details": ("पतीची माहिती", "पति की जानकारी"),
    "Admission": ("दाखल", "भर्ती"),
    "Admission & discharge": ("दाखल व सोडणे", "भर्ती व छुट्टी"),
    "Examination": ("तपासणी", "जाँच"),
    "Follow-up examination": ("पुढील तपासणी", "अगली जाँच"),
    "Diagnosis": ("निदान", "निदान"),
    "Discharge card": ("डिस्चार्ज कार्ड", "डिस्चार्ज कार्ड"),
    "Risk factors & history": ("धोक्याचे घटक व इतिहास", "जोखिम कारक व इतिहास"),
    "Menstrual & obstetric history": ("मासिक पाळी व प्रसूती इतिहास", "मासिक धर्म व प्रसूति इतिहास"),
    "Labour & delivery record": ("प्रसूती नोंद", "प्रसव रिकॉर्ड"),
    "Maternal condition & post-delivery": (
        "मातेची स्थिती व प्रसूतीनंतर",
        "माता की स्थिति व प्रसव के बाद",
    ),
    "Responsible for payment of bills": ("बिल भरण्यास जबाबदार", "बिल भुगतान हेतु उत्तरदायी"),
    "Signatures": ("स्वाक्षऱ्या", "हस्ताक्षर"),
    "Consent media": ("संमती माध्यमे", "सहमति मीडिया"),
}

#: Never machine-translated - see rule 2 in the module docstring.
_UNTRANSLATABLE_TYPES = {"consent_text", "static_text"}


def _apply(target: dict[str, Any], key: str, glossary: dict[str, tuple[str, str]]) -> None:
    """Fill `<key>_mr` / `<key>_hi` from the glossary, never overwriting."""
    english = target.get(key)
    if not isinstance(english, str):
        return
    entry = glossary.get(english.strip())
    if entry is None:
        return
    marathi, hindi = entry
    target.setdefault(f"{key}_mr", marathi)
    target.setdefault(f"{key}_hi", hindi)
    # An explicit None in the source should still be filled.
    if target.get(f"{key}_mr") is None:
        target[f"{key}_mr"] = marathi
    if target.get(f"{key}_hi") is None:
        target[f"{key}_hi"] = hindi


def _localize_field(field: dict[str, Any]) -> None:
    if field.get("type") not in _UNTRANSLATABLE_TYPES:
        _apply(field, "label", GLOSSARY)
    for option in field.get("options") or []:
        _apply(option, "label", GLOSSARY)
    for row in field.get("grid_rows") or []:
        _apply(row, "label", GLOSSARY)
    for column in field.get("columns") or []:
        _localize_field(column)


def localize(definition: dict[str, Any]) -> dict[str, Any]:
    """Fill in Marathi and Hindi from the glossary. Mutates and returns `definition`.

    Hand-written translations already in the schema always win - the glossary
    only fills gaps.
    """
    _apply(definition, "title", TITLE_GLOSSARY)
    for section in definition.get("sections", []):
        _apply(section, "title", TITLE_GLOSSARY)
        for field in section.get("fields", []):
            _localize_field(field)
    return definition


def coverage(definition: dict[str, Any]) -> dict[str, int]:
    """How many translatable labels ended up with each language. Used by tests."""
    total = marathi = hindi = 0
    for section in definition.get("sections", []):
        for field in section.get("fields", []):
            if field.get("type") in _UNTRANSLATABLE_TYPES:
                continue
            total += 1
            marathi += bool(field.get("label_mr"))
            hindi += bool(field.get("label_hi"))
    return {"total": total, "mr": marathi, "hi": hindi}
