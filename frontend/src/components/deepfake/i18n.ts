export interface DeepfakeUiStrings {
  pageCode: string
  pageTitle: string
  pageSubtitle: string
  noticeTitle: string
  noticeBody: string
  selectLanguageLabel: string
  availableBadge: string
  enterLabTitle: string
  enterLabBody: string
  enterLabCta: string
  changeLanguage: string
  allDifficulties: string
  beginner: string
  intermediate: string
  advanced: string
  casesLabel: string
  completedLabel: string
  correctLabel: string
  incorrectLabel: string
  voiceLabel: string
  syntheticBadge: string
  selectDrillTitle: string
  selectDrillBody: string
  rule1: string
  rule2: string
  rule3: string
  progressTitle: string
  languagesPractised: string
  subtitlesOn: string
  subtitlesOff: string
  replay: string
  investigationTitle: string
  q1Title: string
  q1Genuine: string
  q1Ai: string
  q2Title: string
  q2Hint: string
  q3Title: string
  q3No: string
  q3Yes: string
  q4Title: string
  submitBtn: string
  submittingBtn: string
  loginPrompt: string
  loginBtn: string
  resultCorrect: string
  resultUnsafe: string
  scoreLabel: string
  savedResultNote: string
  verdictCheck: string
  trustCheck: string
  signsMatched: string
  passLabel: string
  missLabel: string
  indicatorsTitle: string
  recommendedTitle: string
  newBadgesTitle: string
  tryNextCase: string
  resetReview: string
  difficultyLabel: (d: string) => string
  noMediaNote: string
  speakerLabel: string
  playbackError: string
}

const EN: DeepfakeUiStrings = {
  pageCode: 'deepfake-lab',
  pageTitle: 'Multilingual Audio Deepfake Lab',
  pageSubtitle: 'Pre-generated fictional AI voice calls and memos to practise cross-language verification habits',
  noticeTitle: 'Synthetic training audio notice',
  noticeBody: 'Every call and voice memo in this lab is a fictional, pre-generated AI training exhibit created for education only. Cordon does not analyse live calls or claim automated deepfake detection.',
  selectLanguageLabel: 'Training language',
  availableBadge: 'ready',
  enterLabTitle: 'Choose your investigation language',
  enterLabBody: 'Pick a language with full spoken audio, synchronized subtitles, questions, and explanations ready to play.',
  enterLabCta: 'Enter audio lab',
  changeLanguage: 'Language',
  allDifficulties: 'All levels',
  beginner: 'Easy',
  intermediate: 'Medium',
  advanced: 'Hard',
  casesLabel: 'Audio cases',
  completedLabel: 'Completed',
  correctLabel: 'Correct',
  incorrectLabel: 'Incorrect',
  voiceLabel: 'Audio',
  syntheticBadge: 'Fictional AI voice training clip',
  selectDrillTitle: 'Select a voice scenario to investigate',
  selectDrillBody: 'Choose a fictional AI voice call or memo from the library. Listen carefully, follow the synced captions if helpful, and answer all four investigation questions.',
  rule1: '1. Never authorise transfers or share codes solely because a voice sounds familiar.',
  rule2: '2. Pause and verify through a pre-stored phone number, official app, or internal ticket.',
  rule3: '3. Agree on an offline family or team safe-word for genuine urgent emergencies.',
  progressTitle: 'Language training progress',
  languagesPractised: 'Languages practised',
  subtitlesOn: 'Captions on',
  subtitlesOff: 'Captions off',
  replay: 'Replay',
  investigationTitle: 'Interactive investigation',
  q1Title: '1. Is this recording genuine or AI-generated?',
  q1Genuine: 'Genuine recording',
  q1Ai: 'AI-generated / synthetic',
  q2Title: '2. Which suspicious signs did you notice?',
  q2Hint: 'Select all warning signs that apply',
  q3Title: '3. Would you trust this caller based on this clip alone?',
  q3No: 'No — verify independently',
  q3Yes: 'Yes — trust the caller',
  q4Title: '4. What would you do next?',
  submitBtn: 'Submit investigation',
  submittingBtn: 'Grading investigation',
  loginPrompt: 'Sign in to save your multilingual investigation progress, earn XP, and unlock badges.',
  loginBtn: 'Log in',
  resultCorrect: 'Safe investigation verdict',
  resultUnsafe: 'Unsafe response',
  scoreLabel: 'Score',
  savedResultNote: 'saved result shown again',
  verdictCheck: 'Audio authenticity',
  trustCheck: 'Trust decision',
  signsMatched: 'Warning signs spotted',
  passLabel: 'Correct',
  missLabel: 'Missed',
  indicatorsTitle: 'Manipulation indicators',
  recommendedTitle: 'Recommended defence habit',
  newBadgesTitle: 'Badges unlocked',
  tryNextCase: 'Next scenario',
  resetReview: 'Review audio again',
  difficultyLabel: (d) => (d === 'beginner' ? 'Easy' : d === 'intermediate' ? 'Medium' : 'Hard'),
  noMediaNote: 'Audio track unavailable for this case.',
  speakerLabel: 'Fictional speaker',
  playbackError: 'Could not play audio clip. Try reloading or using the transcript below.',
}

const HI: DeepfakeUiStrings = {
  pageCode: 'deepfake-lab',
  pageTitle: 'बहुभाषी ऑडियो डीपफेक लैब',
  pageSubtitle: 'कई भाषाओं में सत्यापन की आदत बनाने के लिए पहले से तैयार काल्पनिक एआई वॉइस कॉल और मेमो',
  noticeTitle: 'सिंथेटिक प्रशिक्षण ऑडियो सूचना',
  noticeBody: 'इस लैब की सभी कॉल और वॉइस मेमो केवल शिक्षा के लिए तैयार काल्पनिक एआई प्रशिक्षण उदाहरण हैं। कॉर्डन लाइव कॉल का विश्लेषण या स्वचालित डीपफेक पहचान का दावा नहीं करता।',
  selectLanguageLabel: 'प्रशिक्षण भाषा',
  availableBadge: 'उपलब्ध',
  enterLabTitle: 'अपनी जांच की भाषा चुनें',
  enterLabBody: 'ऐसी भाषा चुनें जिसके लिए पूर्ण ऑडियो, सिंक्रनाइज़्ड सबटाइटल, प्रश्न और व्याख्या उपलब्ध हैं।',
  enterLabCta: 'ऑडियो लैब में प्रवेश करें',
  changeLanguage: 'भाषा',
  allDifficulties: 'सभी स्तर',
  beginner: 'आसान',
  intermediate: 'मध्यम',
  advanced: 'कठिन',
  casesLabel: 'ऑडियो परिदृश्य',
  completedLabel: 'पूर्ण',
  correctLabel: 'सही',
  incorrectLabel: 'गलत',
  voiceLabel: 'ऑडियो',
  syntheticBadge: 'काल्पनिक एआई वॉइस प्रशिक्षण क्लिप',
  selectDrillTitle: 'जांच के लिए कोई ऑडियो परिदृश्य चुनें',
  selectDrillBody: 'लाइब्रेरी से एक काल्पनिक एआई वॉइस कॉल या मेमो चुनें। ध्यान से सुनें, सबटाइटल पढ़ें और चारों जांच प्रश्नों का उत्तर दें।',
  rule1: '1. केवल जानी-पहचानी आवाज के आधार पर भुगतान या ओटीपी साझा न करें।',
  rule2: '2. पहले से सेव नंबर, आधिकारिक ऐप या आंतरिक टिकट से स्वतंत्र रूप से पुष्टि करें।',
  rule3: '3. असली आपातकालीन स्थिति के लिए परिवार या टीम में एक सीक्रेट कोडवर्ड तय रखें।',
  progressTitle: 'भाषा-वार प्रशिक्षण प्रगति',
  languagesPractised: 'अभ्यास की गई भाषाएं',
  subtitlesOn: 'सबटाइटल चालू',
  subtitlesOff: 'सबटाइटल बंद',
  replay: 'दोबारा चलाएं',
  investigationTitle: 'इंटरैक्टिव जांच',
  q1Title: '1. क्या यह रिकॉर्डिंग असली है या एआई-जनित?',
  q1Genuine: 'असली रिकॉर्डिंग',
  q1Ai: 'एआई-जनित / सिंथेटिक',
  q2Title: '2. आपने कौन से संदिग्ध संकेत सुने?',
  q2Hint: 'जो भी चेतावनी संकेत सही लगें, सभी चुनें',
  q3Title: '3. क्या आप केवल इस क्लिप पर भरोसा करेंगे?',
  q3No: 'नहीं — अलग से सत्यापित करें',
  q3Yes: 'हां — कॉलर पर भरोसा करें',
  q4Title: '4. इसके बाद आप क्या करेंगे?',
  submitBtn: 'जांच जमा करें',
  submittingBtn: 'जांच जांची जा रही है',
  loginPrompt: 'अपनी प्रगति सेव करने, एक्सपी कमाने और बैज पाने के लिए लॉग इन करें।',
  loginBtn: 'लॉग इन',
  resultCorrect: 'सुरक्षित जांच निर्णय',
  resultUnsafe: 'असुरक्षित प्रतिक्रिया',
  scoreLabel: 'स्कोर',
  savedResultNote: 'सहेजा गया परिणाम दिखाया गया',
  verdictCheck: 'ऑडियो की प्रामाणिकता',
  trustCheck: 'विश्वास निर्णय',
  signsMatched: 'पहचाने गए संकेत',
  passLabel: 'सही',
  missLabel: 'छूट गया',
  indicatorsTitle: 'हेरफेर के संकेत',
  recommendedTitle: 'अनुशंसित सुरक्षा आदत',
  newBadgesTitle: 'नए बैज मिले',
  tryNextCase: 'अगला परिदृश्य',
  resetReview: 'ऑडियो फिर से सुनें',
  difficultyLabel: (d) => (d === 'beginner' ? 'आसान' : d === 'intermediate' ? 'मध्यम' : 'कठिन'),
  noMediaNote: 'इस परिदृश्य के लिए ऑडियो उपलब्ध नहीं है।',
  speakerLabel: 'काल्पनिक वक्ता',
  playbackError: 'ऑडियो क्लिप नहीं चल सकी। कृपया नीचे ट्रांसक्रिप्ट देखें या दोबारा प्रयास करें।',
}

const MR: DeepfakeUiStrings = {
  pageCode: 'deepfake-lab',
  pageTitle: 'बहुभाषिक ऑडिओ डीपफेक लॅब',
  pageSubtitle: 'अनेक भाषांमध्ये पडताळणीची सवय लावण्यासाठी पूर्वनिर्मित काल्पनिक एआय व्हॉईस कॉल आणि मेमो',
  noticeTitle: 'कृत्रिम प्रशिक्षण ऑडिओ सूचना',
  noticeBody: 'या लॅबमधील सर्व कॉल आणि व्हॉईस मेमो केवळ शिक्षणासाठी तयार केलेली काल्पनिक एआय प्रशिक्षण सामग्री आहे. कॉर्डन थेट कॉलचे विश्लेषण किंवा स्वयंचलित डीपफेक ओळखीचा दावा करत नाही.',
  selectLanguageLabel: 'प्रशिक्षण भाषा',
  availableBadge: 'उपलब्ध',
  enterLabTitle: 'तुमची तपासणी भाषा निवडा',
  enterLabBody: 'ज्या भाषेसाठी पूर्ण ऑडिओ, सिंक्रोनाईज्ड सबटायटल्स, प्रश्न आणि स्पष्टीकरण उपलब्ध आहे ती भाषा निवडा.',
  enterLabCta: 'ऑडिओ लॅबमध्ये प्रवेश करा',
  changeLanguage: 'भाषा',
  allDifficulties: 'सर्व स्तर',
  beginner: 'सोपे',
  intermediate: 'मध्यम',
  advanced: 'कठीण',
  casesLabel: 'ऑडिओ उदाहरणे',
  completedLabel: 'पूर्ण',
  correctLabel: 'बरोबर',
  incorrectLabel: 'चुकीचे',
  voiceLabel: 'ऑडिओ',
  syntheticBadge: 'काल्पनिक एआय व्हॉईस प्रशिक्षण क्लिप',
  selectDrillTitle: 'तपासणीसाठी एक ऑडिओ उदाहरण निवडा',
  selectDrillBody: 'लायब्ररीमधून काल्पनिक एआय व्हॉईस कॉल किंवा मेमो निवडा. लक्षपूर्वक ऐका, सबटायटल्स पहा आणि चारही तपासणी प्रश्नांची उत्तरे द्या.',
  rule1: '1. केवळ ओळखीच्या आवाजावर पैसे पाठवू किंवा ओटीपी देऊ नका.',
  rule2: '2. जतन केलेल्या नंबरवर, अधिकृत ॲपवर किंवा कार्यालयीन तिकिटावरून स्वतंत्र पडताळणी करा.',
  rule3: '3. खऱ्या आपत्कालीन परिस्थितीसाठी कुटुंब किंवा टीममध्ये गुप्त सांकेतिक शब्द ठरवून ठेवा.',
  progressTitle: 'भाषा-निहाय प्रशिक्षण प्रगती',
  languagesPractised: 'सराव केलेल्या भाषा',
  subtitlesOn: 'सबटायटल्स सुरू',
  subtitlesOff: 'सबटायटल्स बंद',
  replay: 'पुन्हा चालवा',
  investigationTitle: 'इंटरॲक्टिव्ह तपासणी',
  q1Title: '1. हे रेकॉर्डिंग खरे आहे की एआय-निर्मित?',
  q1Genuine: 'खरे रेकॉर्डिंग',
  q1Ai: 'एआय-निर्मित / कृत्रिम',
  q2Title: '2. तुम्हाला कोणते संशयास्पद संकेत जाणवले?',
  q2Hint: 'लागू होणारे सर्व इशाऱ्याचे संकेत निवडा',
  q3Title: '3. केवळ या क्लिपवरून तुम्ही या कॉलरवर विश्वास ठेवाल का?',
  q3No: 'नाही — स्वतंत्र खात्री करा',
  q3Yes: 'होय — कॉलरवर विश्वास ठेवा',
  q4Title: '4. यानंतर तुम्ही काय कराल?',
  submitBtn: 'तपासणी सादर करा',
  submittingBtn: 'उत्तर तपासले जात आहे',
  loginPrompt: 'तुमची प्रगती जतन करण्यासाठी, XP मिळवण्यासाठी आणि बॅज जिंकण्यासाठी लॉग इन करा.',
  loginBtn: 'लॉग इन',
  resultCorrect: 'सुरक्षित तपासणी निर्णय',
  resultUnsafe: 'असुरक्षित प्रतिसाद',
  scoreLabel: 'गुण',
  savedResultNote: 'जतन केलेला निकाल पुन्हा दाखवला आहे',
  verdictCheck: 'ऑडिओची सत्यता',
  trustCheck: 'विश्वास निर्णय',
  signsMatched: 'ओळखलेले संकेत',
  passLabel: 'बरोबर',
  missLabel: 'राहिले',
  indicatorsTitle: 'फसवणुकीचे संकेत',
  recommendedTitle: 'शिफारस केलेली सुरक्षा सवय',
  newBadgesTitle: 'नवीन बॅज मिळाले',
  tryNextCase: 'पुढील उदाहरण',
  resetReview: 'ऑडिओ पुन्हा ऐका',
  difficultyLabel: (d) => (d === 'beginner' ? 'सोपे' : d === 'intermediate' ? 'मध्यम' : 'कठीण'),
  noMediaNote: 'या उदाहरणासाठी ऑडिओ उपलब्ध नाही.',
  speakerLabel: 'काल्पनिक वक्ता',
  playbackError: 'ऑडिओ क्लिप चालवता आली नाही. कृपया खालील लिखाण पहा किंवा पुन्हा प्रयत्न करा.',
}

export function getDeepfakeStrings(lang: string): DeepfakeUiStrings {
  if (lang === 'hi') return HI
  if (lang === 'mr') return MR
  return EN
}
