# رسالة مقترحة للفريق

مساء الخير يا جماعة،

حابب نبدأ نجهّز لمشروعنا بعد الـmidterms: **Embodied Local-AI Robot**. الفكرة إننا نبني mobile robot متحرك على 4WD base، له torso وhead بيتحركوا، OLED face، gestures، camera، sensors، وmic وspeaker راكبين عليه. الـESP32 مسؤول عن real-time control والسلامة، والـlaptop/GPU يشغّل محليًا الـcomputer vision والـspeech والـLLM-based task planner. الهدف مش مجرد إننا نشغّل LLM؛ الهدف إن الروبوت يسمع أوامر، يفهم المشهد، يختار action آمن، ينفّذه، وبعدها يتأكد إذا المهمة نجحت.

## ليه GitHub؟

هنستخدم GitHub عشان شغل 19 شخص مايبقاش ملفات بتتبعَت لبعض أو تعديلات بتدوس على بعض. كل task هيكون لها Issue وowner؛ كل واحد يشتغل على branch، يعمل commit وpush، وبعدها يفتح Pull Request للمراجعة قبل ما ندمج في `main`. كلنا هنستخدمه، سواء بنكتب code أو documentation أو بننسّق integration. مش مطلوب Codespaces ومش محتاجين اشتراك مدفوع؛ كل واحد يقدر يشتغل من local VS Code وGitHub Desktop أو Git، بحسابه العادي.

• Git/GitHub بالمصري: https://elzero.org/category/courses/git-and-github/  
• Git/GitHub بالإنجليزي: https://www.youtube.com/watch?v=zTjRZNkhiEU  
• GitHub Flow الرسمي: https://docs.github.com/en/get-started/using-github/github-flow

مطلوب من كل شخص يعمل onboarding PR بسيط بعد ما ننشئ الـrepo، عشان نتأكد إن طريقة الشغل واضحة قبل ما نبدأ integrations.

## تقسيم مبدئي للشغل

إحنا 19، فاقتراحي 3 أشخاص للـhardware/mechanical بما فيهم أنا، و16 للـsoftware موزعين على firmware، vision/navigation، voice/audio، agent/orchestration، وdashboard/integration/docs. أنا همسك قيادة ومتابعة الـhardware، وهكون موجود مع كل software split كمان للتنسيق والمساعدة في debugging والـreview والـintegration؛ كل مجموعة يبقى ليها owner واضح، ومش هنسيب أي module من غير متابعة.

لغاتنا الأساسية: **C++** للـESP32 firmware باستخدام Arduino-ESP32 framework، و**Python** للـAI والـvision والـvoice والـdashboard على الـlaptop. الـJSON هيكون format للـmessages بين الأجزاء، مش لغة برمجة. هنبدأ بواجهات واضحة وactions محدودة وآمنة؛ الـLLM يقترح task، لكن firmware هو اللي يفرض حدود الحركة والـstop.

• C++ بالمصري: https://www.youtube.com/watch?v=XDuWyYxksXU&list=PLDoPjvoNmBAwy-rS6WKudwVeb_x63EzgS  
• ESP32 بالمصري: https://www.youtube.com/playlist?list=PLfgCIULRQavz1evD_oQMN4ytBSf3rSJqi  
• Python بالمصري: https://www.youtube.com/playlist?list=PLDoPjvoNmBAyE_gei5d18qkfIe-Z8mocs  
• Python بالإنجليزي: https://www.youtube.com/watch?v=rfscVS0vtbw  
• OpenCV بالإنجليزي: https://www.youtube.com/watch?v=oXlwWbU8l2o

ممكن نستعين بـAI tools في الشرح والـcoding والـdebugging، وأنا strongly encourage ده، بس لازم أي حد يضيف code يكون فاهمه ويقدر يشرحه ويعدله. مش هنعمل vibe coding ونmerge code محدش فاهمه؛ كل شغل هيبقى small changes وPR review.

## الـhardware والميزانية

هنبني **robot واحد على مراحل**، مش هنشتري كل حاجة مرة واحدة:

1. **Stage 1:** قاعدة الحركة، motors، ESP32، battery/power، encoders، sensors، وemergency stop. التقدير الحالي حوالي **EGP 13,700 للمجموعة كلها**؛ لو اتقسم بالتساوي على 19 يبقى حوالي **EGP 720 للشخص**.
2. **Stage 2:** camera، onboard mic وspeaker، OLED face، head pan/tilt، arm gestures، shell والطباعة/الدهان. التقدير حوالي **EGP 7,900 للمجموعة**؛ حوالي **EGP 415 للشخص** لو اتقسم بالتساوي.

يعني تقدير النسخة الأساسية كلها حوالي **EGP 21,600 للروبوت**، أو تقريبًا **EGP 1,135 للفرد على المرحلتين**. دي أرقام تخطيطية من أسعار أونلاين، مش طلب دفع دلوقتي ولا quote نهائي؛ لسه هنراجع الأسعار والـscope والـBOM بعد الـmidterms، ومفيش شراء قبل ما نتفق على الأرقام. الـLiDAR upgrade اختياري ومش داخل في الرقم الأساسي، وممكن نأجله أو نستغنى عنه. لو التكلفة مش مناسبة للفريق، نتناقش في تقليل الـscope أو مراحل أبسط قبل ما حد يلتزم بأي مساهمة.

## الخطة والتوقيت

دلوقتي نجهز GitHub، نتعلم الـworkflow، نقسم modules، ونتفق على interfaces والـBOM. الشراء والتجميع نخطط لهم **بعد الـmidterms**. نقدر نحط هدف demo متكامل في حوالي أسبوعين من الشغل المكثف بعد تجهيز القطع، بس ده target طموح مش ضمان؛ هنثبت الحركة والسلامة الأول وبعدها نضيف الـAI والـgestures والـfinishing.

لو حد عنده اعتراض على الفكرة أو الميزانية، ياريت يقول إيه البديل اللي شايفه مناسب ونقارنه من ناحية الوقت والـcost والـdemo. وأنا فعلًا عايز أسمع أفكاركم وملاحظاتكم قبل ما نثبت الخطة.

الـBOM التفصيلي والـrepo structure هنراجعهم سوا، وأي قرار نهائي هنخليه واضح للفريق كله.
