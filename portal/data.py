"""Uttar Pradesh: 75 districts and 351 tehsils, each in English + Hindi.
Hindi tehsil names follow the UP tehsil list (hindidepartment.com, Nov 2026); English spellings are common usage.
The Tehsil table is copied from here by migration 0004 and can be edited later in Django Admin -> Tehsils
(new tehsils get added there; no code change needed).
Format per line:  District English|जिला हिन्दी|Tehsil=तहसील; Tehsil=तहसील; ..."""

_RAW = """
Agra|आगरा|Agra=आगरा; Fatehabad=फतेहाबाद; Kiraoli=किरावली; Kheragarh=खेरागढ़; Bah=बाह; Etmadpur=एत्मादपुर
Aligarh|अलीगढ़|Koil=कोल; Atrauli=अतरौली; Khair=खैर; Iglas=इगलास; Gabhana=गभाना
Ambedkar Nagar|अम्बेडकर नगर|Akbarpur=अकबरपुर; Tanda=टांडा; Bhiti=भीटी; Jalalpur=जलालपुर; Alapur=आलापुर
Amethi|अमेठी|Gauriganj=गौरीगंज; Amethi=अमेठी; Musafirkhana=मुसाफिरखाना; Tiloi=तिलोई
Amroha|अमरोहा|Amroha=अमरोहा; Hasanpur=हसनपुर; Dhanaura=धनौरा; Naugawan Sadat=नौगावां सादत
Auraiya|औरैया|Auraiya=औरैया; Bidhuna=बिधुना; Ajitmal=अजितमल
Ayodhya|अयोध्या|Sadar=सदर; Sohawal=सोहवल; Bikapur=बीकापुर; Milkipur=मिल्कीपुर; Rudauli=रूदौली
Azamgarh|आजमगढ़|Lalganj=लालगंज; Sadar=सदर; Sagri=सगड़ी; Mehnagar=मेंहनगर; Budhanpur=बूढ़नपुर; Nizamabad=निजामबाद; Martinganj=मार्टीनगंज; Phulpur=फूलपुर
Baghpat|बागपत|Baghpat=बागपत; Baraut=बड़ौत; Khekra=खेकड़ा
Bahraich|बहराइच|Payagpur=पयागपुर; Nanpara=नानपारा; Motipur=मोतीपुर; Mahasi=महसी; Bahraich=बहराइच; Kaiserganj=कैसरगंज
Ballia|बलिया|Ballia Sadar=बलिया (सदर); Belthara Road=बेल्थरा रोड; Bansdih=बॉसडीह; Rasra=रसड़ा; Sikandarpur=सिकंदरपुर; Bairia=बैरिया
Balrampur|बलरामपुर|Balrampur=बलरामपुर; Tulsipur=तुलसीपुर; Utraula=उत्तरौला
Banda|बाँदा|Banda=बाँदा; Paillani=पैलानी; Baberu=बबेरू; Atarra=अतर्रा; Naraini=नरैनी
Barabanki|बाराबंकी|Nawabganj=नवाबगंज; Fatehpur=फतेहपुर; Ramsanehi Ghat=रामसनेही घाट; Haidergarh=हैदरगढ़; Ramnagar=रामनगर; Siraoli Gauspur=सिरौली ग़ौसपुर
Bareilly|बरेली|Aonla=आंवला; Baheri=बहेड़ी; Bareilly=बरेली; Faridpur=फरीदपुर; Mirganj=मीरगंज; Nawabganj=नवाबगंज
Basti|बस्ती|Basti Sadar=बस्ती सदर; Harraiya=हर्रैया; Bhanpur=भानपुर; Rudhauli=रूधौली
Bhadohi|भदोही|Bhadohi=भदोही; Aurai=औराई; Gyanpur=ज्ञानपुर
Bijnor|बिजनौर|Bijnor=बिजनौर; Chandpur=चांदपुर; Dhampur=धामपुर; Nagina=नगीना; Najibabad=नजीबाबाद
Budaun|बदायूँ|Budaun Sadar=बदायूँ सदर; Bisauli=बिसौली; Bilsi=बिल्सी; Dataganj=दातागंज; Sahaswan=सहसवान
Bulandshahr|बुलंदशहर|Bulandshahr Sadar=बुलंदशहर (सदर); Sikandrabad=सिकंदरबाद; Syana=स्याना; Anupshahr=अनूपशहर; Debai=डिबाई; Shikarpur=शिकारपुर; Khurja=खुर्जा
Chandauli|चंदौली|Chandauli Sadar=चंदौली सदर; Sakaldiha=सकलडीहा; Chakia=चकिया; Mughalsarai=मुगलसराय; Naugarh=नौगढ़
Chitrakoot|चित्रकूट|Karwi=कर्वी; Mau=मऊ; Manikpur=मानिकपुर; Rajapur=राजापुर
Deoria|देवरिया|Deoria Sadar=देवरिया सदर; Salempur=सेलमपुर; Rudrapur=रूद्रपुर; Barhaj=बरहज; Bhatpar Rani=भाटपर रानी
Etah|एटा|Etah=एटा; Aliganj=अलीगंज; Jalesar=जलेसर
Etawah|इटावा|Etawah=इटावा; Bharthana=भरथना; Jaswantnagar=जसवंतनगर; Saifai=सैफई; Chakarnagar=चकरनगर; Takha=ताखा
Farrukhabad|फर्रूखाबाद|Farrukhabad=फर्रूख़ाबाद; Kaimganj=कायमगंज; Amritpur=अमृतपुर
Fatehpur|फतेहपुर|Fatehpur=फतेहपुर; Bindki=बिन्दकी; Khaga=खागा
Firozabad|फिरोजाबाद|Firozabad=फ़िरोजाबाद; Shikohabad=शिकोहाबाद; Tundla=टूंडला; Jasrana=जसराना; Sirsaganj=सिरसागंज
Gautam Buddha Nagar|गौतमबुद्ध नगर|Sadar=सदर; Dadri=दादरी; Jewar=जेवर
Ghaziabad|गाजियाबाद|Ghaziabad=गाजियाबाद; Modinagar=मोदीनगर; Loni=लोनी
Ghazipur|गाजीपुर|Sadar=सदर; Zamania=जमानिया; Jakhania=जखनिया; Muhammadabad=मुहम्मदाबाद; Saidpur=सैदपुर; Kasimabad=कासिमाबाद; Sevrai=सेवराई
Gonda|गोंडा|Karnailganj=करनैलगंज; Gonda=गोण्डा; Mankapur=मनकापुर; Tarabganj=तरबगंज
Gorakhpur|गोरखपुर|Sadar=सदर; Campierganj=कैम्पियरगंज; Bansgaon=बांसगांव; Khajani=खजनी; Chauri Chaura=चौरीचौरा; Sahjanwa=सहजनवा; Gola=गोला
Hamirpur|हमीरपुर|Hamirpur=हमीरपुर; Maudaha=मौदहा; Rath=राठ; Sarila=सरीला
Hapur|हापुड़|Hapur=हापुड़; Garhmukteshwar=गढ़मुक्तेश्वर; Dhaulana=धौलाना
Hardoi|हरदोई|Hardoi=हरदोई; Shahabad=शाहाबाद; Sawayajpur=सवायजपुर; Bilgram=बिलग्राम; Sandila=संडीला
Hathras|हाथरस|Hathras=हाथरस; Sadabad=सादाबाद; Sikandra Rao=सिकंदराराऊ; Sasni=सासनी
Jalaun|जालौन|Jalaun=जालौन; Konch=कौंच; Orai=उरई; Madhogarh=माधौगढ़; Kalpi=कालपी
Jaunpur|जौनपुर|Jaunpur Sadar=जौनपुर (सदर); Badlapur=बदलापुर; Kerakat=केराकत; Machhlishahr=मछलीशहर; Mariahu=मरियाहू; Shahganj=शाहगंज
Jhansi|झाँसी|Jhansi=झाँसी; Mauranipur=मऊरानीपुर; Moth=मोठ; Tehrauli=टहरौली; Garautha=गरौठा
Kannauj|कन्नौज|Kannauj=कन्नौज; Chhibramau=छिबरामऊ; Tirwa=तिर्वा; Haseran=हसेरन
Kanpur Dehat|कानपुर देहात|Akbarpur=अकबरपुर; Bhognipur=भोगनीपुर; Derapur=डेरापुर; Rasulabad=रसूलाबाद; Maitha=मैथा; Sikandra=सिकन्दरा
Kanpur Nagar|कानपुर नगर|Kanpur Nagar=कानपुर नगर; Bilhaur=बिल्हौर; Ghatampur=घाटमपुर; Narwal=नरवल
Kasganj|कासगंज|Kasganj=कासगंज; Patiyali=पटियाली; Sahawar=सहावर
Kaushambi|कौशाम्बी|Manjhanpur=मंझनपुर; Sirathu=सिराथू; Chail=चायल
Kushinagar|कुशीनगर|Padrauna=पडरौना; Kasia=कसिया; Hata=हाटा; Tamkuhi Raj=तमकुहीराज; Captainganj=कप्तानगंज; Khadda=खड्डा
Lakhimpur Kheri|लखीमपुर खीरी|Lakhimpur=लखीमपुर; Mohammadi=मोहम्मदी; Gola=गोला; Nighasan=निघासन; Dhaurahra=धौरहरा; Palia=पलिया; Mitauli=मितौली
Lalitpur|ललितपुर|Lalitpur=ललितपुर; Talbehat=तालबेहट; Mehrauni=महरौनी; Madawra=मदावरा; Pali=पाली
Lucknow|लखनऊ|Sadar=सदर; Sarojini Nagar=सरोजनी नगर; Bakshi Ka Talab=बख्शी का तालाब; Malihabad=मलीहाबाद; Mohanlalganj=मोहनलाल गंज
Maharajganj|महराजगंज|Maharajganj Sadar=महाराजगंज (सदर); Pharenda=फरेंदा; Nichlaul=निचलौल; Nautanwa=नौतनवा
Mahoba|महोबा|Mahoba=महोबा; Charkhari=चरखारी; Kulpahar=कुलपहाड़
Mainpuri|मैनपुरी|Mainpuri=मैनपुरी; Karhal=करहल; Kishni=किशनी; Kurawali=कुरावली; Ghiror=घिरोर; Bhongaon=भोगांव
Mathura|मथुरा|Mathura=मथुरा; Mahavan=महावन; Chhata=छाता; Mant=मंट; Govardhan=गोवर्धन
Mau|मऊ|Mau=मऊ; Muhammadabad Gohna=मुहम्मदाबाद गोहना; Ghosi=घोसी; Madhuban=मधुबन
Meerut|मेरठ|Meerut=मेरठ; Mawana=मवाना; Sardhana=सरधना
Mirzapur|मिर्ज़ापुर|Mirzapur Sadar=मिर्ज़ापुर (सदर); Chunar=चुनार; Marihan=मरिहान; Lalganj=लालगंज
Moradabad|मुरादाबाद|Moradabad=मुरादाबाद; Bilari=बिलारी; Kanth=कांठ; Thakurdwara=ठाकुरद्वारा
Muzaffarnagar|मुजफ्फरनगर|Sadar=सदर; Jansath=जानसठ; Khatauli=खतौली; Budhana=बुढ़ाना
Pilibhit|पीलीभीत|Pilibhit=पीलीभीत; Bisalpur=बीसलपुर; Puranpur=पूरनपुर; Kalinagar=कलीनगर; Amariya=अमरिया
Pratapgarh|प्रतापगढ़|Raniganj=रानीगंज; Sadar=सदर; Kunda=कुंडा; Lalganj=लालगंज; Patti=पट्टी
Prayagraj|प्रयागराज|Karchhana=करछना; Koraon=कोरांव; Phulpur=फूलपुर; Bara=बारा; Meja=मेजा; Sadar=सदर; Soraon=सोरांव; Handia=हंडिया
Raebareli|रायबरेली|Raebareli=रायबरेली; Salon=सलोन; Lalganj=लालगंज; Dalmau=डलमऊ; Unchahar=ऊंचाहार; Maharajganj=महाराजगंज
Rampur|रामपुर|Sadar=सदर; Bilaspur=बिलासपुर; Milak=मिलक; Shahabad=शाहाबाद; Suar=सवार; Tanda=टांडा
Saharanpur|सहारनपुर|Saharanpur Sadar=सहारनपुर (सदर); Behat=बेहट; Nakur=नकुड; Deoband=देवबन्द; Rampur Maniharan=रामपुर मनिहारन
Sambhal|सम्भल|Sambhal=सम्भल; Chandausi=चंदौसी; Gunnaur=गुन्नौर
Sant Kabir Nagar|संत कबीर नगर|Khalilabad=खलीलाबाद; Mehdawal=मेहदावल; Dhanghata=धनघटा
Shahjahanpur|शाहजहाँपुर|Sadar=सदर; Powayan=पुवायाँ; Tilhar=तिलहर; Jalalabad=जलालाबाद; Kalan=कलान
Shamli|शामली|Shamli=शामली; Kairana=कैराना; Un=उन
Shravasti|श्रावस्ती|Bhinga=भिनगा; Ikauna=इकौना; Jamunaha=जमुनहा
Siddharthnagar|सिद्धार्थनगर|Naugarh=नौगढ़; Bansi=बांसी; Domariyaganj=डुमरियागंज; Itwa=इटवा; Shohratgarh=शोहरतगढ़
Sitapur|सीतापुर|Sitapur=सीतापुर; Misrikh=मिश्रिख; Maholi=महोली; Mahmudabad=महमूदाबाद; Biswan=बिसवां; Sidhauli=सिधौली; Laharpur=लहरपुर
Sonbhadra|सोनभद्र|Robertsganj=रॉबर्ट्सगंज; Ghorawal=घोरावल; Duddhi=दुद्धी; Obra=ओबरा
Sultanpur|सुल्तानपुर|Sadar=सदर; Jaisinghpur=जयसिंहपुर; Lambhua=लम्भुआ; Kadipur=कादीपुर; Baldirai=बल्दीराय
Unnao|उन्नाव|Unnao=उन्नाव; Safipur=सफीपुर; Hasanganj=हसनगंज; Purwa=पुरवा; Bighapur=बीघापुर; Bangarmau=बांगरमऊ
Varanasi|वाराणसी|Varanasi Sadar=वाराणसी (सदर); Pindra=पिंड्रा; Rajatalab=राजातालाब
"""

TEHSILS = {}          # {'Agra': [('Agra', 'आगरा'), ...]}
DISTRICT_HI = {}      # {'Agra': 'आगरा'}
for _line in _RAW.strip().splitlines():
    _en, _hi, _rest = _line.split('|')
    DISTRICT_HI[_en] = _hi
    TEHSILS[_en] = [tuple(p.strip() for p in item.split('=')) for item in _rest.split(';') if item.strip()]

DISTRICTS = sorted(DISTRICT_HI)
assert len(DISTRICTS) == 75, len(DISTRICTS)


# Districts where policing is run by a Police Commissionerate (Commissioner of Police).
# Source: UP govt - Lucknow & Gautam Buddha Nagar (2020), Kanpur Nagar & Varanasi (2021), Agra, Ghaziabad & Prayagraj (2022/23).
# Used only to PRE-SELECT the officer title in the appointment letter; the approver can always change it.
COMMISSIONERATE_DISTRICTS = {'Lucknow', 'Gautam Buddha Nagar', 'Kanpur Nagar', 'Varanasi', 'Agra', 'Ghaziabad', 'Prayagraj'}
