"""릴스 주제 목록: 검색어, 방, 문제 상황, 그림, 기본 대본.

- must: "+"로 나눈 묶음마다 하나씩은 상품 이름에 있어야 함. "!" 뒤의 말은 있으면 안 됨 (그림과 다른 종류를 막음)
- pos: wall(벽) / table(탁자 위) / floor(바닥). 그림은 wall은 중심, 나머지는 바닥 중앙이 (0,0)
- lines: 장면 9개의 기본 자막. AI 대본이 규칙을 어기면 이 자막을 씀
"""
P, C, R, Y, W, G, S, O = "#123A35", "#FFF8E7", "#E4573D", "#FFD34E", "#FFFDF6", "#8D9A9C", "#C6D0D3", "#F2A65A"


def t(key, name, query, must, room, fx, pos, act, svg, lines):
    must, _, no = must.partition("!")
    return dict(key=key, name=name, query=query, must=[g.split(",") for g in must.split("+")], no=[w for w in no.split(",") if w], room=room, fx=fx, pos=pos, act=act, svg=svg,
                lines=[x.strip().split("/") for x in lines.strip().split("\n")])


THEMES = [
 t("nightlight", "콘센트 야간등", "콘센트 야간등 플러그 취침등", "콘센트,플러그+야간,센서등,취침등,무드등,수면등!자석,충전식,건전지,멀티탭,커버,스위치", "hall", "dark", "wall", "glow",
   f'<rect x="-62" y="-20" width="124" height="130" rx="18" fill="{W}" stroke="{S}" stroke-width="5"/><circle cx="-20" cy="80" r="8" fill="{P}"/><circle cx="20" cy="80" r="8" fill="{P}"/><rect x="-48" y="-92" width="96" height="136" rx="40" fill="#FFE08A" stroke="{W}" stroke-width="10"/>',
   """한밤중 물 마시러/나갈 때
불 켜자니 눈부시고/안 켜자니 캄캄해요
발밑이 안 보이면/걸음이 조심스럽죠
콘센트에 꽂는/야간등
은은한 빛이/발밑을 비춰요
침실에서 화장실까지/길목에 두세요
사기 전에/콘센트 위치 확인
가끔 마른 천으로/먼지를 닦아주세요
부모님 댁 복도,/오늘 밤 살펴보세요"""),
 t("bathchair", "목욕의자", "욕실 목욕의자 미끄럼방지", "목욕의자,욕실의자,샤워의자,목욕탕의자!등받이,접이식,벽걸이,커버", "bath", "wet", "floor", "pulse",
   f'<path d="M-105 0L-82 -150M105 0L82 -150M-50 0L-40 -150M50 0L40 -150" stroke="{G}" stroke-width="18" stroke-linecap="round"/><rect x="-125" y="-182" width="250" height="42" rx="20" fill="{W}" stroke="{S}" stroke-width="5"/><circle cx="-50" cy="-161" r="8" fill="{S}"/><circle cx="0" cy="-161" r="8" fill="{S}"/><circle cx="50" cy="-161" r="8" fill="{S}"/><path d="M-118 0H-92M92 0H118M-62 0H-38M38 0H62" stroke="{P}" stroke-width="16" stroke-linecap="round"/>',
   """서서 머리 감을 때/힘들지 않으세요?
바닥은 젖어 있고/눈은 감게 되죠
한 발로 서서/발 씻기는 더 불안해요
욕실에 두는/목욕의자
앉아서 천천히/씻을 수 있어요
샤워기 가까이/평평한 곳에
사기 전에/높이부터 재보세요
쓰고 난 뒤에는/물기를 털어주세요
부모님 댁 욕실에/앉을 곳이 있나요?"""),
 t("shoehorn", "긴 구두주걱", "긴 구두주걱 롱", "구두주걱,구두헤라,슈혼+긴,롱,대형,특대!휴대용,미니", "entry", "bend", "wall", "wobble",
   f'<rect x="-34" y="-190" width="68" height="18" rx="9" fill="{G}"/><circle cx="0" cy="-150" r="22" fill="none" stroke="#9A5B32" stroke-width="12"/><path d="M-12 -128H12L16 70Q44 150 0 190Q-44 150 -16 70Z" fill="#B97F4B"/><path d="M0 80Q16 130 0 170" stroke="#8F5A31" stroke-width="7" fill="none" stroke-linecap="round"/>',
   """신발 신을 때마다/허리 숙이시나요?
뒤꿈치를 구겨/신게 되기도 하죠
한 발로 서서/신으면 휘청해요
현관에 거는/긴 구두주걱
덜 숙이고/신발을 신어요
신발장 옆/손 닿는 높이에
사기 전에/길이부터 확인
걸어둘 고리도/함께 준비하세요
부모님 댁 현관에/하나 걸어 드리세요"""),
 t("stepstool", "발판 스툴", "미끄럼방지 발판 스툴 주방", "발판,디딤대+스툴,미끄럼,논슬립,의자,주방!매트,사다리,변기,차량,자동차,목욕", "kitchen", "high", "floor", "pulse",
   f'<path d="M-130 0L-100 -130H100L130 0H92L78 -62H-78L-92 0Z" fill="{O}"/><rect x="-118" y="-152" width="236" height="32" rx="12" fill="#D98A3C"/><path d="M-80 -136H80" stroke="{C}" stroke-width="7" stroke-dasharray="16 12"/><path d="M-132 0H-92M92 0H132" stroke="{P}" stroke-width="14" stroke-linecap="round"/>',
   """높은 찬장 물건/어떻게 꺼내세요?
의자를 밟고/올라가시나요?
바퀴 달린 의자는/특히 위험해요
넓게 딛는/발판 스툴
두 발을 올리고/천천히 꺼내요
평평한 바닥에/놓고 쓰세요
사기 전에/견디는 무게 확인
자주 쓰는 물건은/아래 칸으로 옮겨요
부모님 댁 찬장,/높지 않은가요?"""),
 t("cablebox", "멀티탭 정리함", "멀티탭 정리함 전선 정리", "멀티탭,전선,케이블+정리함,정리박스,정리 박스,보관함", "living", "cable", "floor", "pulse",
   f'<rect x="-150" y="-120" width="300" height="120" rx="20" fill="{W}" stroke="{S}" stroke-width="5"/><rect x="-158" y="-142" width="316" height="36" rx="14" fill="#B97F4B"/><rect x="-26" y="-60" width="52" height="14" rx="7" fill="{S}"/><path d="M150 -30H200" stroke="{P}" stroke-width="10" stroke-linecap="round"/>',
   """거실 바닥 전선,/그대로 두셨나요?
이리저리 엉킨 선이/발에 걸려요
먼지까지 쌓이면/청소도 어렵죠
선을 모아 담는/멀티탭 정리함
엉킨 전선이/한곳에 모여요
사람이 안 다니는/벽 쪽에 두세요
사기 전에/멀티탭 길이 재기
안에 쌓인 먼지도/가끔 닦아주세요
부모님 댁 거실,/바닥을 살펴보세요"""),
 t("doorseal", "문풍지", "문틈 막이 문풍지 바람막이", "문풍지,문틈,틈막이!자켓,점퍼,텐트,커튼", "entry", "cold", "floor", "pulse",
   f'<rect x="-170" y="-520" width="340" height="520" rx="8" fill="#8F5A31"/><rect x="-135" y="-480" width="270" height="180" rx="6" fill="#A66C3E"/><circle cx="125" cy="-235" r="16" fill="{Y}"/><rect x="-178" y="-34" width="356" height="34" rx="14" fill="{P}"/><path d="M-170 -17H170" stroke="{Y}" stroke-width="6"/>',
   """현관 앞에 서면/발이 시리시죠?
문틈으로 찬바람이/계속 들어와요
보일러를 틀어도/바닥이 서늘해요
문틈에 붙이는/문풍지
벌어진 틈을/막아줘요
문 아래와 옆/틈을 먼저 찾아요
사기 전에/틈 두께부터 재기
붙이기 전에는/먼지를 닦아주세요
부모님 댁 문틈,/손을 대보세요"""),
 t("hygrometer", "온습도계", "디지털 온습도계 큰글씨", "온습도계!차량,냉장고,아날로그", "bedroom", "dry", "table", "pulse",
   f'<rect x="-120" y="-170" width="240" height="170" rx="26" fill="{W}" stroke="{S}" stroke-width="6"/><rect x="-96" y="-146" width="192" height="122" rx="12" fill="#D7E6DC"/><path d="M-50 -122V-74" stroke="{R}" stroke-width="16" stroke-linecap="round"/><circle cx="-50" cy="-60" r="18" fill="{R}"/><path d="M44 -124Q78 -80 44 -54Q10 -80 44 -124Z" fill="#3E93C6"/>',
   """자고 일어나면/목이 칼칼한가요?
방이 건조한지/느낌으로는 몰라요
온도만 보고/보일러를 올리게 되죠
숫자로 보여주는/온습도계
온도와 습도를/한눈에 봐요
창가와 난방기에서/떨어진 곳에
사기 전에/글자 크기 확인
건전지 종류도/미리 봐두세요
부모님 댁 안방,/습도는 어떨까요?"""),
 t("jaropener", "병뚜껑 오프너", "병뚜껑 오프너 병따개 다용도", "오프너,병따개+뚜껑!와인,캔따개,전동,자동", "kitchen", "hard", "table", "wobble",
   f'<rect x="-70" y="-150" width="140" height="150" rx="22" fill="#CFE3DB" stroke="{S}" stroke-width="5"/><rect x="-62" y="-100" width="124" height="92" rx="14" fill="{R}"/><rect x="-74" y="-186" width="148" height="42" rx="10" fill="{G}"/><path d="M-100 -198Q0 -236 100 -198L235 -180Q256 -166 235 -152L96 -152" fill="none" stroke="{O}" stroke-width="26" stroke-linecap="round" stroke-linejoin="round"/>',
   """꽉 닫힌 병뚜껑,/어떻게 여세요?
고무장갑 끼고/한참을 씨름하죠
손에 힘을 줄수록/미끄러지고요
뚜껑을 잡아 돌리는/병뚜껑 오프너
손잡이를 잡고/돌려서 열어요
싱크대 서랍/첫 칸에 두세요
사기 전에/뚜껑 크기 확인
쓰고 난 뒤에는/씻어서 말려요
부모님 댁 주방에/하나 있으신가요?"""),
 t("wallclock", "큰 글씨 벽시계", "큰글씨 벽시계 무소음", "벽시계!디지털,전자,LED,무브먼트,부품", "living", "blur", "wall", "tick",
   f'<circle r="150" fill="{P}"/><circle r="126" fill="{W}"/><g font-size="52" font-weight="900" fill="{P}" text-anchor="middle"><text y="-66">12</text><text x="88" y="18">3</text><text y="106">6</text><text x="-88" y="18">9</text></g><path id="hand" d="M0 0V-84" stroke="{R}" stroke-width="10" stroke-linecap="round"/><path d="M0 0L44 26" stroke="{P}" stroke-width="14" stroke-linecap="round"/><circle r="12" fill="{P}"/>',
   """시계 보려고/가까이 가시나요?
숫자가 작으면/멀리서 안 보여요
안경부터 찾다가/시간이 가죠
숫자가 큼직한/벽시계
소파에 앉아서도/알아보기 쉬워요
자주 앉는 자리/맞은편에
사기 전에/벽에 걸 곳 확인
건전지 교체도/쉬운지 보세요
부모님 댁 시계,/잘 보이나요?"""),
 t("grabber", "집게 손", "집게손 물건 줍기 집게 롱집게", "집게손,줍기,롱집게,픽업툴!주방,요리,빨래,헤어,고기", "living", "drop", "wall", "wobble",
   f'<g transform="rotate(28)"><rect x="-9" y="-130" width="18" height="270" rx="9" fill="{G}"/><path d="M-9 -125Q-58 -165 -22 -215M9 -125Q58 -165 22 -215" fill="none" stroke="{R}" stroke-width="18" stroke-linecap="round"/><path d="M0 140V196M0 150Q52 150 48 196" fill="none" stroke="{P}" stroke-width="24" stroke-linecap="round"/></g>',
   """떨어진 리모컨/어떻게 주우세요?
소파 밑으로/쏙 들어가면 막막해요
몸을 깊이 숙이면/일어나기도 힘들죠
멀리서 집는/집게 손
선 채로/가벼운 물건을 집어요
소파 옆/손 닿는 곳에
사기 전에/길이와 무게 확인
유리나 무거운 건/집지 마세요
부모님 댁 소파 옆,/하나 놓아 드리세요"""),
 t("slippers", "미끄럼방지 실내화", "미끄럼방지 거실화 실내화", "실내화,거실화,슬리퍼+미끄럼,논슬립!욕실,화장실,학생,층간", "hall", "cold", "floor", "wobble",
   f'<g transform="translate(-20 -34) scale(1.9)" style="--c:#2F6F9F"><use href="#slip" x="-22" y="-14"/><use href="#slip" x="22" y="12"/></g>',
   """겨울 마룻바닥,/맨발이세요?
발은 시리고/양말은 미끄러워요
헐렁한 신발은/걸을 때 벗겨지죠
바닥을 잡아주는/실내화
발을 감싸고/편하게 걸어요
침대와 현관 옆/두 곳에
사기 전에/발 길이부터 재기
바닥이 닳으면/새것으로 바꿔요
부모님 실내화,/바닥을 보세요"""),
 t("cornerguard", "모서리 보호대", "모서리 보호대 가구 투명", "모서리,코너+보호대,보호캡,보호 캡,가드!선반,벽지", "living", "hard", "floor", "pulse",
   f'<rect x="-200" y="-210" width="400" height="34" rx="6" fill="#A66C3E"/><path d="M-170 -176V0M170 -176V0" stroke="#8F5A31" stroke-width="26"/><path d="M-212 -222H-140V-196Q-186 -196 -186 -150H-212ZM212 -222H140V-196Q186 -196 186 -150H212Z" fill="{Y}" stroke="{P}" stroke-width="6" stroke-linejoin="round"/>',
   """탁자 모서리에/부딪힌 적 있죠?
밤에 지나가다/툭 부딪히기 쉬워요
뾰족한 모서리는/더 아프고요
모서리에 씌우는/보호대
뾰족한 곳을/둥글게 감싸요
탁자와 선반/자주 지나는 쪽에
사기 전에/모서리 두께 재기
붙일 곳은 먼저/깨끗이 닦아요
부모님 댁 탁자,/뾰족하지 않나요?"""),
 t("tumbler", "보온 물병", "보온병 원터치 텀블러 가벼운", "보온병,텀블러,보온물병!세트,케이스,커버,빨대", "bedroom", "dry", "table", "wobble",
   f'<rect x="-56" y="-230" width="112" height="230" rx="26" fill="#2F6F9F"/><rect x="-60" y="-272" width="120" height="58" rx="16" fill="{P}"/><rect x="-34" y="-180" width="16" height="120" rx="8" fill="#6FA6CC"/><path d="M56 -170Q112 -165 106 -110Q100 -68 56 -72" fill="none" stroke="{P}" stroke-width="16"/>',
   """자다가 목마를 때/어떻게 하세요?
어두운 주방까지/걸어가야 하죠
머리맡 유리컵은/쏟기도 쉬워요
머리맡에 두는/보온 물병
누운 자리 옆에서/바로 마셔요
손이 닿는/협탁 위에
사기 전에/뚜껑 여는 법 확인
뚜껑 안쪽까지/매일 씻어주세요
부모님 머리맡에/물이 있나요?"""),
 t("flashlight", "손전등", "LED 손전등 충전식 가정용", "손전등,후레쉬,후레시,플래시+LED!헤드,캠핑랜턴,카메라,자전거", "bedroom", "dark", "table", "glow",
   f'<rect x="-150" y="-78" width="200" height="62" rx="16" fill="{R}"/><path d="M50 -84L120 -108V14L50 -10Z" fill="{P}"/><rect x="116" y="-112" width="20" height="130" rx="8" fill="#FFE08A"/><rect x="-60" y="-90" width="46" height="18" rx="8" fill="{Y}"/>',
   """갑자기 정전되면/무엇부터 찾으세요?
휴대폰도 어디 있는지/안 보이죠
더듬거리며 걷다/부딪히기 쉬워요
머리맡에 두는/손전등
버튼을 누르면/앞이 환해요
침대 옆/늘 같은 자리에
사기 전에/충전 방식 확인
한 달에 한 번/켜지는지 보세요
부모님 댁 손전등,/어디 있나요?"""),
 t("squeegee", "욕실 스퀴지", "욕실 스퀴지 물기제거 바닥", "스퀴지,물기제거!걸레,흡입,전동", "bath", "wet", "wall", "swipe",
   f'<rect x="-14" y="-40" width="28" height="200" rx="14" fill="{O}"/><rect x="-130" y="-76" width="260" height="44" rx="14" fill="{W}" stroke="{S}" stroke-width="5"/><rect x="-138" y="-98" width="276" height="26" rx="8" fill="{P}"/>',
   """샤워 끝난 욕실,/그냥 나오시나요?
바닥에 남은 물은/잘 안 말라요
다음 사람이/미끄러질 수 있죠
물기를 밀어내는/욕실 스퀴지
배수구 쪽으로/쓱 밀어요
문 옆에 걸고/나오면서 한 번
사기 전에/손잡이 길이 확인
고무 날은/물로 헹궈 말려요
부모님 댁 욕실에/걸어 드리세요"""),
 t("blanket", "무릎담요", "무릎담요 극세사 겨울", "담요,블랭킷!전기,온열,USB,발열", "living", "cold", "floor", "pulse",
   f'<rect x="-190" y="-250" width="380" height="190" rx="40" fill="#5E8278"/><rect x="-215" y="-140" width="430" height="110" rx="30" fill="#4C6E65"/><path d="M-170 -30V0M170 -30V0" stroke="{P}" stroke-width="20" stroke-linecap="round"/><path d="M-70 -262H110V-40Q20 -20 -70 -40Z" fill="{O}"/><path d="M-70 -200H110M-70 -130H110M-10 -262V-32M50 -262V-32" stroke="{C}" stroke-width="8"/>',
   """거실에 앉아 있으면/무릎이 시린가요?
난방을 올려도/금방 식는 느낌이죠
두꺼운 이불은/거실에서 번거로워요
소파에 두는/무릎담요
무릎 위에/가볍게 덮어요
자주 앉는 자리/등받이에
사기 전에/크기와 세탁법 확인
걸을 때는 끌리지/않게 내려놓아요
부모님 댁 소파에/한 장 놓아 드리세요"""),
 t("laundry", "바퀴 빨래바구니", "바퀴달린 빨래바구니 이동식", "빨래바구니,세탁바구니,빨래통,빨래함+바퀴,이동식,캐스터", "living", "heavy", "floor", "swipe",
   f'<path d="M-140 -230H140L112 -40H-112Z" fill="{W}" stroke="{S}" stroke-width="6"/><path d="M-84 -190L-74 -80M-28 -190L-25 -80M28 -190L25 -80M84 -190L74 -80" stroke="{S}" stroke-width="14" stroke-linecap="round"/><path d="M-120 -236Q-70 -300 -10 -244Q50 -310 120 -236Z" fill="{O}"/><circle cx="-86" cy="-20" r="20" fill="{P}"/><circle cx="86" cy="-20" r="20" fill="{P}"/>',
   """젖은 빨래 들고/베란다까지 가세요?
물기 먹은 빨래는/생각보다 무거워요
앞이 안 보여/발도 걸리기 쉽죠
밀고 다니는/바퀴 빨래바구니
들지 않고/밀어서 옮겨요
세탁기 바로 옆에/세워두세요
사기 전에/문턱 높이 확인
한 번에 조금씩/나눠 담으세요
부모님 댁 빨래,/무겁지 않나요?"""),
 t("bench", "현관 의자", "현관 의자 벤치 신발 신는 의자", "벤치,의자,스툴+현관,신발!야외,접이식,수납장,신발장", "entry", "bend", "floor", "pulse",
   f'<rect x="-180" y="-170" width="360" height="46" rx="20" fill="{R}"/><rect x="-168" y="-128" width="336" height="20" fill="#A66C3E"/><path d="M-145 -108V0M145 -108V0M-145 -44H145" stroke="#8F5A31" stroke-width="20" stroke-linecap="round"/>',
   """신발 신을 때/벽을 짚으시나요?
한 발로 서면/몸이 흔들려요
바닥에 앉으면/일어나기 힘들죠
현관에 두는/작은 의자
앉아서 두 발 모두/편하게 신어요
문이 열리는 자리는/피해서 두세요
사기 전에/현관 폭부터 재기
흔들리지 않는지/먼저 앉아보세요
부모님 댁 현관에/앉을 곳이 있나요?"""),
]
