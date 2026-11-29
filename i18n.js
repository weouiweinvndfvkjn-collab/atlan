/* Atlanta Market — four-language layer (RU / EN / 中文 / 한국어).
   Loaded after the markup and before the app script. */
(function () {
  'use strict';

  var KEY = 'atlanta_lang';
  var SKIP_KEY = 'atlanta_skip_splash';

  var LANGS = {
    ru: { name: 'Русский', short: 'RU', locale: 'ru-RU', html: 'ru' },
    en: { name: 'English', short: 'EN', locale: 'en-US', html: 'en' },
    zh: { name: '中文', short: '中文', locale: 'zh-CN', html: 'zh-CN' },
    ko: { name: '한국어', short: 'KO', locale: 'ko-KR', html: 'ko' }
  };

  var TITLES = {
    ru: 'Atlanta Market — подарки Telegram',
    en: 'Atlanta Market — Telegram gifts',
    zh: 'Atlanta Market — Telegram 礼物',
    ko: 'Atlanta Market — Telegram 선물'
  };

  /* ru source, en, zh, ko */
  var ROWS = [
    ['Только в Telegram', 'Telegram only', '仅限 Telegram', 'Telegram 전용'],
    ['Atlanta Market работает как мини-приложение. Открой его через бота — так безопаснее и быстрее.', 'Atlanta Market runs as a mini app. Open it through the bot — safer and faster.', 'Atlanta Market 以小程序形式运行。请通过机器人打开，更安全、更快捷。', 'Atlanta Market는 미니 앱으로 작동합니다. 봇을 통해 열면 더 안전하고 빠릅니다.'],
    ['Открыть Telegram', 'Open Telegram', '打开 Telegram', 'Telegram 열기'],
    ['Внутри Telegram приложение открывается мгновенно.', 'Inside Telegram the app opens instantly.', '在 Telegram 内应用会立即打开。', 'Telegram 안에서는 앱이 즉시 열립니다.'],
    ['Если возникли сложности — напиши @AtlantaSupport', 'If you have any issues — message @AtlantaSupport', '如有问题，请联系 @AtlantaSupport', '문제가 있으면 @AtlantaSupport로 문의하세요'],
    ['Собираем подарки', 'Collecting gifts', '正在收集礼物', '선물을 모으는 중'],
    ['Рассыпаем коллекцию', 'Scattering the collection', '正在散开收藏', '컬렉션을 흩뿌리는 중'],
    ['Почти готово', 'Almost ready', '即将完成', '거의 완료'],
    ['Добро пожаловать', 'Welcome', '欢迎', '환영합니다'],

    ['Пополнить баланс', 'Top up balance', '充值余额', '잔액 충전'],
    ['Язык', 'Language', '语言', '언어'],
    ['Покупай', 'Buy', '购买', '구매하세요'],
    ['и продавай', 'and sell', '出售', '판매하세요'],
    ['Подарки Telegram', 'Telegram Gifts', 'Telegram 礼物', 'Telegram 선물'],
    ['Покупка и продажа за TON. Заработанное выводим в рублях на карту.', 'Buy and sell for TON. Cash out your earnings in dollars to a card.', '使用 TON 买卖。收益可提现为人民币到银行卡。', 'TON으로 사고팔고, 수익은 원화로 카드에 출금하세요.'],
    ['В продаже', 'On sale', '在售', '판매 중'],
    ['Мин. цена', 'Min. price', '最低价', '최저가'],
    ['Оборот', 'Volume', '交易额', '거래량'],
    ['Коллекций', 'Collections', '收藏系列', '컬렉션'],
    ['шт', 'pcs', '个', '개'],
    ['Мои подарки', 'My gifts', '我的礼物', '내 선물'],
    ['Вывести в ₽', 'Withdraw to $', '提现为 ¥', '₩로 출금'],
    ['Вывести в рублях', 'Withdraw in dollars', '提现为人民币', '원화 출금'],
    ['О редкости', 'About rarity', '关于稀有度', '희귀도 안내'],
    ['Минимальная цена - 1 TON', 'Minimum price — 1 TON', '最低价格 — 1 TON', '최저가 — 1 TON'],
    ['Номер куплен', 'Number purchased', '号码已购买', '번호를 구매했습니다'],
    ['Подарок отправлен', 'Gift sent', '礼物已发送', '선물을 보냈습니다'],
    ['Покупка', 'Purchase', '购买', '구매'],
    ['Продажа', 'Sale', '出售', '판매'],
    ['Подарки', 'Gifts', '礼物', '선물'],
    ['Коллекционные номера', 'Collectible numbers', '收藏号码', '컬렉션 번호'],
    ['Поиск: Plush Pepe, Onyx Black, #4821…', 'Search: Plush Pepe, Onyx Black, #4821…', '搜索：Plush Pepe、Onyx Black、#4821…', '검색: Plush Pepe, Onyx Black, #4821…'],
    ['Фильтр коллекций', 'Filter collections', '筛选收藏', '컬렉션 필터'],
    ['Сначала новые', 'Newest first', '最新优先', '최신순'],
    ['Сначала дешёвые', 'Cheapest first', '价格从低到高', '낮은 가격순'],
    ['Сначала дорогие', 'Most expensive first', '价格从高到低', '높은 가격순'],
    ['По редкости', 'By rarity', '按稀有度', '희귀도순'],
    ['Коллекция', 'Collection', '收藏', '컬렉션'],
    ['Редкие номера +888 с красивыми комбинациями цифр. Нажми на карточку — откроется окно покупки.', 'Rare +888 numbers with beautiful digit combinations. Tap a card to open the purchase window.', '稀有的 +888 号码，拥有漂亮的数字组合。点击卡片即可打开购买窗口。', '아름다운 숫자 조합의 희귀 +888 번호. 카드를 누르면 구매 창이 열립니다.'],
    ['Подарки, офферы и история покупок в одном месте.', 'Gifts, offers and purchase history in one place.', '礼物、报价和购买记录，尽在一处。', '선물, 오퍼, 구매 내역을 한곳에서.'],
    ['Как добавить подарок', 'How to add a gift', '如何添加礼物', '선물 추가 방법'],
    ['Избранное', 'Favorites', '收藏夹', '즐겨찾기'],
    ['Офферы', 'Offers', '报价', '오퍼'],
    ['История', 'History', '记录', '내역'],
    ['Вывод в рублях', 'Withdraw in dollars', '提现为人民币', '원화 출금'],
    ['Доступно от 1 TON · баланс', 'Available from 1 TON · balance', '最低 1 TON · 余额', '최소 1 TON · 잔액'],
    ['О выводе', 'About withdrawal', '关于提现', '출금 안내'],
    ['Банковская карта', 'Bank card', '银行卡', '은행 카드'],
    ['По номеру телефона', 'By phone number', '手机号', '전화번호'],
    ['Банк', 'Bank', '银行', '은행'],
    ['Номер карты', 'Card number', '卡号', '카드 번호'],
    ['Сумма в TON', 'Amount in TON', 'TON 金额', 'TON 금액'],
    ['ВСЁ', 'ALL', '全部', '전액'],
    ['Вы получите', 'You will receive', '您将收到', '받게 될 금액'],
    ['Обновить курс', 'Refresh rate', '刷新汇率', '환율 새로고침'],
    ['Итоговая сумма фиксируется при создании заявки.', 'The final amount is locked when the request is created.', '最终金额在创建申请时锁定。', '최종 금액은 신청 생성 시 고정됩니다.'],
    ['Вывод обрабатывается до 24 часов.', 'Withdrawals are processed within 24 hours.', '提现将在 24 小时内处理。', '출금은 24시간 이내에 처리됩니다.'],
    ['История операций', 'Transaction history', '交易记录', '거래 내역'],
    ['Ивент', 'Events', '活动', '이벤트'],
    ['Акции, розыгрыши и бонусы для активных трейдеров подарков.', 'Promotions, giveaways and bonuses for active gift traders.', '为活跃的礼物交易者提供促销、抽奖和奖励。', '활발한 선물 트레이더를 위한 프로모션, 추첨, 보너스.'],
    ['Об акциях', 'About promotions', '关于活动', '프로모션 안내'],
    ['Розыгрыш недели', 'Weekly giveaway', '每周抽奖', '주간 추첨'],
    ['500 TON за покупку', '500 TON for a purchase', '购买即赢 500 TON', '구매 시 500 TON'],
    ['Купи любой подарок до конца недели — попадёшь в розыгрыш 500 TON и трёх редких подарков.', 'Buy any gift before the end of the week to enter the draw for 500 TON and three rare gifts.', '周末前购买任意礼物，即可参与 500 TON 和三个稀有礼物的抽奖。', '이번 주 안에 아무 선물이나 구매하면 500 TON과 희귀 선물 3개 추첨에 참여합니다.'],
    ['Участвовать', 'Join', '参与', '참여하기'],
    ['Кэшбэк', 'Cashback', '返现', '캐시백'],
    ['5% с каждого вывода', '5% on every withdrawal', '每笔提现返 5%', '출금마다 5%'],
    ['Выводи рубли на карту и получай кэшбэк TON на баланс. Начисление в течение суток после выплаты.', 'Withdraw money to a card and get TON cashback to your balance. Credited within 24 hours after payout.', '将资金提现到银行卡，即可获得 TON 返现到余额。将在付款后 24 小时内到账。', '카드로 출금하고 TON 캐시백을 잔액으로 받으세요. 지급 후 24시간 이내에 적립됩니다.'],
    ['Реферальная программа', 'Referral program', '推荐计划', '추천 프로그램'],
    ['10 TON за друга', '10 TON per friend', '邀请好友得 10 TON', '친구당 10 TON'],
    ['Пригласи друга по своей ссылке. Он совершит первую покупку — ты получишь 10 TON на баланс.', 'Invite a friend with your link. They make their first purchase — you get 10 TON to your balance.', '通过您的链接邀请好友。好友完成首次购买，您将获得 10 TON 到余额。', '링크로 친구를 초대하세요. 친구가 첫 구매를 하면 10 TON이 잔액에 적립됩니다.'],
    ['Скопировать ссылку', 'Copy link', '复制链接', '링크 복사'],
    ['Баланс', 'Balance', '余额', '잔액'],
    ['Потрачено', 'Spent', '已消费', '사용액'],
    ['Покупок', 'Purchases', '购买次数', '구매 수'],
    ['Пополнение зачисляется мгновенно и хранится на устройстве.', 'Top-ups are credited instantly and stored on your device.', '充值即时到账，并保存在您的设备上。', '충전은 즉시 반영되며 기기에 저장됩니다.'],
    ['Сумма пополнения', 'Top-up amount', '充值金额', '충전 금액'],
    ['Пополнить', 'Top up', '充值', '충전'],
    ['Вывести средства', 'Withdraw funds', '提取资金', '자금 출금'],
    ['Вывод TON на внешний кошелёк.', 'Withdraw TON to an external wallet.', '将 TON 提现到外部钱包。', '외부 지갑으로 TON을 출금합니다.'],
    ['Адрес TON кошелька', 'TON wallet address', 'TON 钱包地址', 'TON 지갑 주소'],
    ['Сумма вывода', 'Withdrawal amount', '提现金额', '출금 금액'],
    ['Вывести', 'Withdraw', '提现', '출금'],
    ['Поддержка: @AtlantaSupport', 'Support: @AtlantaSupport', '支持：@AtlantaSupport', '지원: @AtlantaSupport'],
    ['Банкинг: @AtlantaPay', 'Banking: @AtlantaPay', '银行服务：@AtlantaPay', '뱅킹: @AtlantaPay'],
    ['Мои офферы', 'My offers', '我的报价', '내 오퍼'],
    ['Частые вопросы', 'FAQ', '常见问题', '자주 묻는 질문'],
    ['Как быстро приходят рубли?', 'How fast does the payout arrive?', '提现多久到账？', '출금은 얼마나 빨리 도착하나요?'],
    ['Заявка на вывод обрабатывается до 24 часов. Сумма в рублях фиксируется в момент создания заявки, поэтому курс не изменится по дороге.', 'Withdrawal requests are processed within 24 hours. The payout amount is locked when the request is created, so the rate will not change along the way.', '提现申请将在 24 小时内处理。提现金额在创建申请时锁定，因此汇率不会中途变化。', '출금 신청은 24시간 이내에 처리됩니다. 출금 금액은 신청 생성 시 고정되므로 도중에 환율이 변하지 않습니다.'],
    ['Что значит редкость подарка?', 'What does gift rarity mean?', '礼物的稀有度是什么意思？', '선물 희귀도는 무엇을 의미하나요?'],
    ['Редкость зависит от модели: чем меньше процент выпадения, тем реже подарок и выше цена. Уровни: обычный, редкий, эпический и легендарный.', 'Rarity depends on the model: the lower the drop rate, the rarer the gift and the higher the price. Tiers: common, rare, epic and legendary.', '稀有度取决于款式：掉落率越低，礼物越稀有，价格越高。等级：普通、稀有、史诗和传奇。', '희귀도는 모델에 따라 다릅니다. 드롭률이 낮을수록 더 희귀하고 가격이 높습니다. 등급: 일반, 희귀, 에픽, 레전더리.'],
    ['Можно ли вернуть подарок на маркет?', 'Can I return a gift to the market?', '可以把礼物退回市场吗？', '선물을 마켓에 되돌릴 수 있나요?'],
    ['Да. В «Моих подарках» у каждого подарка есть кнопка «Продать» — маркет выкупит его за 92% текущей цены.', 'Yes. In "My gifts" every gift has a "Sell" button — the market will buy it back at 92% of the current price.', '可以。在“我的礼物”中，每个礼物都有“出售”按钮，市场会以当前价格的 92% 回购。', '네. "내 선물"에서 각 선물에 "판매" 버튼이 있으며, 마켓이 현재 가격의 92%로 매입합니다.'],
    ['Это настоящие подарки?', 'Are these real gifts?', '这些是真实的礼物吗？', '실제 선물인가요?'],
    ['Это демонстрационная версия: каталог собран из реальных изображений подарков Telegram, а баланс и сделки хранятся только на твоём устройстве.', 'This is a demo version: the catalog is built from real Telegram gift images, and the balance and deals are stored only on your device.', '这是演示版本：目录由真实的 Telegram 礼物图片组成，余额和交易仅存储在您的设备上。', '데모 버전입니다. 카탈로그는 실제 Telegram 선물 이미지로 구성되었으며, 잔액과 거래는 기기에만 저장됩니다.'],
    ['Демо-версия · данные хранятся на устройстве', 'Demo version · data stored on device', '演示版本 · 数据保存在设备上', '데모 버전 · 데이터는 기기에 저장'],
    ['Маркет', 'Market', '市场', '마켓'],
    ['Вывод', 'Withdraw', '提现', '출금'],
    ['Профиль', 'Profile', '个人资料', '프로필'],
    ['Закрыть', 'Close', '关闭', '닫기'],
    ['Все коллекции', 'All collections', '全部收藏', '모든 컬렉션'],
    ['Купить', 'Buy', '购买', '구매'],
    ['Показать ещё', 'Show more', '显示更多', '더 보기'],
    ['Все номера в коллекции', 'All numbers collected', '已收集全部号码', '모든 번호 수집 완료'],
    ['Ты выкупил все коллекционные номера маркета.', 'You have bought all collectible numbers on the market.', '您已购买市场上的所有收藏号码。', '마켓의 모든 컬렉션 번호를 구매했습니다.'],
    ['Ничего не найдено', 'Nothing found', '未找到内容', '검색 결과 없음'],
    ['Попробуй изменить фильтры или запрос.', 'Try changing filters or your query.', '请尝试更改筛选条件或搜索词。', '필터나 검색어를 변경해 보세요.'],
    ['Уже в коллекции', 'Already in collection', '已在收藏中', '이미 컬렉션에 있음'],
    ['Этот номер закреплён за твоим аккаунтом.', 'This number is linked to your account.', '此号码已绑定到您的账户。', '이 번호는 계정에 연결되어 있습니다.'],
    ['Номер сразу закрепится за аккаунтом и появится в «Моих подарках».', 'The number will be linked to your account and appear in "My gifts".', '号码将立即绑定到账户并出现在“我的礼物”中。', '번호가 즉시 계정에 연결되고 "내 선물"에 표시됩니다.'],
    ['Формат', 'Format', '格式', '형식'],
    ['Комбинация', 'Combination', '组合', '조합'],
    ['Редкость', 'Rarity', '稀有度', '희귀도'],
    ['Индекс', 'Index', '指数', '지수'],
    ['Цена', 'Price', '价格', '가격'],
    ['Модель', 'Model', '款式', '모델'],
    ['Фон', 'Background', '背景', '배경'],
    ['Номер', 'Number', '编号', '번호'],
    ['В избранное', 'Add to favorites', '加入收藏夹', '즐겨찾기에 추가'],
    ['Коллекции', 'Collections', '收藏', '컬렉션'],
    ['Фильтр по коллекции подарков', 'Filter by gift collection', '按礼物收藏筛选', '선물 컬렉션으로 필터'],
    ['Поиск коллекции', 'Search collections', '搜索收藏', '컬렉션 검색'],
    ['Сбросить фильтр', 'Reset filter', '重置筛选', '필터 초기화'],
    ['Демо-пополнение: сумма зачисляется мгновенно.', 'Demo top-up: the amount is credited instantly.', '演示充值：金额即时到账。', '데모 충전: 금액이 즉시 반영됩니다.'],
    ['Пополнить на', 'Top up', '充值', '충전'],
    ['Привяжи TON кошелёк', 'Connect a TON wallet', '绑定 TON 钱包', 'TON 지갑 연결'],
    ['Подключи кошелёк, чтобы пополнять баланс и выводить TON в один тап. Seed-фраза не запрашивается.', 'Connect a wallet to top up your balance and withdraw TON in one tap. Your seed phrase is never requested.', '连接钱包，一键充值余额和提取 TON。绝不会索要助记词。', '지갑을 연결하면 한 번의 탭으로 잔액을 충전하고 TON을 출금할 수 있습니다. 시드 구문은 요청하지 않습니다.'],
    ['Привязать TON кошелёк', 'Connect TON wallet', '绑定 TON 钱包', 'TON 지갑 연결'],
    ['Скопировать адрес', 'Copy address', '复制地址', '주소 복사'],
    ['Баланс кошелька', 'Wallet balance', '钱包余额', '지갑 잔액'],
    ['Подключено', 'Connected', '已连接', '연결됨'],
    ['Отвязать', 'Unlink', '解绑', '연결 해제'],
    ['Официальный кошелёк TON', 'Official TON wallet', 'TON 官方钱包', '공식 TON 지갑'],
    ['Рекомендуем', 'Recommended', '推荐', '추천'],
    ['Кошелёк с поддержкой TON Connect', 'Wallet with TON Connect support', '支持 TON Connect 的钱包', 'TON Connect 지원 지갑'],
    ['Встроенный кошелёк Telegram', 'Built-in Telegram wallet', 'Telegram 内置钱包', 'Telegram 내장 지갑'],
    ['Выбери кошелёк — мы откроем его для подтверждения привязки. Это займёт пару секунд.', 'Choose a wallet — we will open it to confirm the connection. It takes a couple of seconds.', '选择钱包，我们会打开它来确认绑定。只需几秒钟。', '지갑을 선택하면 연결 확인을 위해 열립니다. 몇 초면 됩니다.'],
    ['Atlanta Market не запрашивает seed-фразу и не хранит приватные ключи.', 'Atlanta Market never asks for your seed phrase and does not store private keys.', 'Atlanta Market 绝不会索要助记词，也不存储私钥。', 'Atlanta Market는 시드 구문을 요청하지 않으며 개인 키를 저장하지 않습니다.'],
    ['Я подтвердил привязку', 'I have confirmed the connection', '我已确认绑定', '연결을 확인했습니다'],
    ['Выбрать другой кошелёк', 'Choose another wallet', '选择其他钱包', '다른 지갑 선택'],
    ['Демо-режим: подтверждение симулируется, реальные средства не списываются.', 'Demo mode: confirmation is simulated, no real funds are charged.', '演示模式：确认为模拟，不会扣除真实资金。', '데모 모드: 확인은 시뮬레이션이며 실제 자금은 차감되지 않습니다.'],
    ['Пополнить с кошелька', 'Top up from wallet', '从钱包充值', '지갑에서 충전'],
    ['Вывести на кошелёк', 'Withdraw to wallet', '提现到钱包', '지갑으로 출금'],
    ['Доступно', 'Available', '可用', '사용 가능'],
    ['Макс', 'Max', '最大', '최대'],
    ['Отвязать кошелёк?', 'Unlink wallet?', '解绑钱包？', '지갑 연결을 해제할까요?'],
    ['Отвязать кошелёк', 'Unlink wallet', '解绑钱包', '지갑 연결 해제'],
    ['Оставить', 'Keep', '保留', '유지'],
    ['Интерфейс мини-приложения', 'Mini app interface', '小程序界面', '미니 앱 인터페이스'],
    ['Редкость подарков', 'Gift rarity', '礼物稀有度', '선물 희귀도'],
    ['Чем реже модель — тем выше цена подарка на маркете.', 'The rarer the model, the higher the gift price on the market.', '款式越稀有，市场上的礼物价格越高。', '모델이 희귀할수록 마켓 가격이 높습니다.'],
    ['Легендарные подарки выкупаются моментально — их в каталоге меньше всего.', 'Legendary gifts sell instantly — they are the rarest in the catalog.', '传奇礼物会立即售出——它们在目录中最稀有。', '레전더리 선물은 즉시 판매됩니다. 카탈로그에서 가장 희귀합니다.'],
    ['Чтобы добавить подарок, открой инструкцию в боте.', 'To add a gift, open the instructions in the bot.', '如需添加礼物，请打开机器人中的说明。', '선물을 추가하려면 봇에서 안내를 여세요.'],
    ['Добавить', 'Add', '添加', '추가'],
    ['Продать', 'Sell', '出售', '판매'],
    ['Отправить', 'Send', '发送', '보내기'],
    ['Стоимость коллекции', 'Collection value', '收藏价值', '컬렉션 가치'],
    ['У вас пока нет подарков', 'You have no gifts yet', '您还没有礼物', '아직 선물이 없습니다'],
    ['После подтверждения покупки подарки и номера появятся здесь.', 'After purchase confirmation, gifts and numbers will appear here.', '购买确认后，礼物和号码将显示在此处。', '구매가 확인되면 선물과 번호가 여기에 표시됩니다.'],
    ['Перейти в маркет', 'Go to market', '前往市场', '마켓으로 이동'],
    ['Избранное пусто', 'Favorites are empty', '收藏夹为空', '즐겨찾기가 비어 있습니다'],
    ['Нажми ♥ на карточке подарка, чтобы сохранить его здесь.', 'Tap ♥ on a gift card to save it here.', '点击礼物卡片上的 ♥ 将其保存到这里。', '선물 카드의 ♥를 눌러 여기에 저장하세요.'],
    ['Смотреть каталог', 'Browse catalog', '浏览目录', '카탈로그 보기'],
    ['Офферов пока нет', 'No offers yet', '暂无报价', '아직 오퍼가 없습니다'],
    ['Здесь появятся созданные и принятые офферы.', 'Created and accepted offers will appear here.', '已创建和已接受的报价将显示在此处。', '생성 및 수락된 오퍼가 여기에 표시됩니다.'],
    ['Создать оффер', 'Create offer', '创建报价', '오퍼 만들기'],
    ['Покупок пока нет', 'No purchases yet', '暂无购买', '아직 구매가 없습니다'],
    ['История операций появится после первой покупки или вывода.', 'Transaction history will appear after your first purchase or withdrawal.', '首次购买或提现后，交易记录将显示在这里。', '첫 구매 또는 출금 후 거래 내역이 표시됩니다.'],
    ['Открыть', 'Open', '打开', '열기'],
    ['Отменить', 'Cancel', '取消', '취소'],
    ['В коллекции', 'In collection', '已收藏', '컬렉션에 있음'],
    ['Коллекционный номер', 'Collectible number', '收藏号码', '컬렉션 번호'],
    ['Выстави подарок на продажу по своей цене.', 'List a gift for sale at your own price.', '以您自己的价格出售礼物。', '원하는 가격으로 선물을 판매하세요.'],
    ['Подарок', 'Gift', '礼物', '선물'],
    ['Цена, TON', 'Price, TON', '价格，TON', '가격, TON'],
    ['Выставить оффер', 'Place offer', '发布报价', '오퍼 등록'],
    ['Маркет удерживает 8% с продажи. Оффер можно отменить в любой момент.', 'The market takes 8% of the sale. You can cancel the offer at any time.', '市场收取 8% 的销售费。您可以随时取消报价。', '마켓은 판매액의 8%를 수수료로 받습니다. 오퍼는 언제든 취소할 수 있습니다.'],
    ['Отправить подарок', 'Send gift', '发送礼物', '선물 보내기'],
    ['Выбери подарок и укажи получателя в Telegram. Отправку нельзя отменить.', 'Choose a gift and specify the recipient in Telegram. Sending cannot be undone.', '选择礼物并指定 Telegram 收件人。发送后无法撤销。', '선물을 선택하고 Telegram 수신자를 지정하세요. 전송은 취소할 수 없습니다.'],
    ['Получатель', 'Recipient', '收件人', '받는 사람'],
    ['Комиссия за отправку — 0 TON. Подарок появится в профиле получателя.', 'Sending fee — 0 TON. The gift will appear in the recipient profile.', '发送手续费为 0 TON。礼物将出现在收件人的个人资料中。', '전송 수수료는 0 TON입니다. 선물은 받는 사람의 프로필에 표시됩니다.'],
    ['Комиссия 0%. Подарок сразу появится в «Моих подарках».', 'Fee 0%. The gift will appear in "My gifts" right away.', '手续费 0%。礼物将立即出现在“我的礼物”中。', '수수료 0%. 선물이 즉시 "내 선물"에 표시됩니다.'],
    ['Операций пока нет', 'No transactions yet', '暂无交易', '아직 거래가 없습니다'],
    ['Здесь появятся пополнения, покупки и выводы.', 'Top-ups, purchases and withdrawals will appear here.', '充值、购买和提现将显示在此处。', '충전, 구매, 출금 내역이 여기에 표시됩니다.'],
    ['Сначала купи подарок', 'Buy a gift first', '请先购买礼物', '먼저 선물을 구매하세요'],
    ['Введи @username получателя', 'Enter the recipient @username', '请输入收件人 @username', '받는 사람 @username을 입력하세요'],
    ['Введите сумму', 'Enter an amount', '请输入金额', '금액을 입력하세요'],
    ['Недостаточно средств', 'Insufficient funds', '余额不足', '잔액이 부족합니다'],
    ['Минимальная сумма — 1 TON', 'Minimum amount — 1 TON', '最低金额为 1 TON', '최소 금액은 1 TON'],
    ['Минимальная сумма вывода — 1 TON', 'Minimum withdrawal — 1 TON', '最低提现金额为 1 TON', '최소 출금 금액은 1 TON'],
    ['Недостаточно средств на балансе', 'Insufficient balance', '余额不足', '잔액이 부족합니다'],
    ['Введите 16 цифр номера карты', 'Enter the 16 digits of the card number', '请输入 16 位卡号', '카드 번호 16자리를 입력하세요'],
    ['Введите номер телефона полностью', 'Enter the full phone number', '请输入完整的手机号', '전화번호를 모두 입력하세요'],
    ['Введите адрес TON кошелька', 'Enter the TON wallet address', '请输入 TON 钱包地址', 'TON 지갑 주소를 입력하세요'],
    ['Заявка создана. Выплата до 24 часов', 'Request created. Payout within 24 hours', '申请已创建。24 小时内付款', '신청이 생성되었습니다. 24시간 이내 지급'],
    ['Номер уже в коллекции', 'Number already in collection', '号码已在收藏中', '번호가 이미 컬렉션에 있습니다'],
    ['Оффер отменён', 'Offer cancelled', '报价已取消', '오퍼가 취소되었습니다'],
    ['Показаны все коллекции', 'All collections shown', '已显示全部收藏', '모든 컬렉션 표시'],
    ['Кошелёк отвязан', 'Wallet unlinked', '钱包已解绑', '지갑 연결이 해제되었습니다'],
    ['Не удалось обновить курс', 'Could not update the rate', '无法更新汇率', '환율을 업데이트하지 못했습니다'],
    ['Заявка на вывод TON создана', 'TON withdrawal request created', 'TON 提现申请已创建', 'TON 출금 신청이 생성되었습니다'],
    ['Вывод TON на кошелёк', 'TON withdrawal to wallet', 'TON 提现到钱包', '지갑으로 TON 출금'],
    ['Пополнение баланса', 'Balance top-up', '余额充值', '잔액 충전'],
    ['без оплаты', 'free', '免费', '무료'],
    ['ч', 'h', '时', '시간'],
    ['мин', 'min', '分', '분'],
    ['сек', 'sec', '秒', '초'],

    ['Обычный', 'Common', '普通', '일반'],
    ['Редкий', 'Rare', '稀有', '희귀'],
    ['Эпический', 'Epic', '史诗', '에픽'],
    ['Легендарный', 'Legendary', '传奇', '레전더리'],
    ['Коллекционный', 'Collectible', '收藏级', '컬렉션'],

    ['Зеркальный', 'Mirror', '镜像', '미러'],
    ['Культовый номер', 'Iconic number', '标志性号码', '아이코닉 번호'],
    ['Четыре дубля', 'Four doubles', '四组双数', '네 쌍 중복'],
    ['Двойной блок', 'Double block', '双区块', '더블 블록'],
    ['Пять в ряд', 'Five in a row', '五连号', '5연속'],
    ['Четыре пары', 'Four pairs', '四对', '네 쌍'],
    ['Последовательность', 'Sequence', '顺子', '연속'],
    ['Повторяющиеся цифры', 'Repeating digits', '重复数字', '반복 숫자'],
    ['Пары цифр', 'Digit pairs', '数字对', '숫자 쌍'],
    ['Уникальный номер', 'Unique number', '唯一号码', '고유 번호'],

    ['Сбербанк', 'Sberbank', 'Sberbank', 'Sberbank'],
    ['Т-Банк', 'T-Bank', 'T-Bank', 'T-Bank'],
    ['Альфа-Банк', 'Alfa-Bank', 'Alfa-Bank', 'Alfa-Bank'],
    ['ВТБ', 'VTB', 'VTB', 'VTB'],
    ['Райффайзен', 'Raiffeisen', 'Raiffeisen', 'Raiffeisen'],
    ['Газпромбанк', 'Gazprombank', 'Gazprombank', 'Gazprombank'],
    ['Озон Банк', 'Ozon Bank', 'Ozon Bank', 'Ozon Bank'],
    ['Яндекс Банк', 'Yandex Bank', 'Yandex Bank', 'Yandex Bank'],

    ['Открой бота Atlanta Market в Telegram, нажми «Маркет» и выбери подарок из каталога. После покупки он появится в «Моих подарках» автоматически.', 'Open the Atlanta Market bot in Telegram, tap "Market" and choose a gift from the catalog. After purchase it will appear in "My gifts" automatically.', '在 Telegram 中打开 Atlanta Market 机器人，点击“市场”并从目录中选择礼物。购买后将自动出现在“我的礼物”中。', 'Telegram에서 Atlanta Market 봇을 열고 "마켓"을 눌러 카탈로그에서 선물을 선택하세요. 구매 후 "내 선물"에 자동으로 표시됩니다.'],
    ['Если подарок уже есть в твоём профиле Telegram — нажми «Добавить» в боте, чтобы синхронизировать коллекцию.', 'If the gift is already in your Telegram profile, tap "Add" in the bot to sync your collection.', '如果礼物已在您的 Telegram 个人资料中，请在机器人中点击“添加”以同步收藏。', '선물이 이미 Telegram 프로필에 있다면 봇에서 "추가"를 눌러 컬렉션을 동기화하세요.'],
    ['Как продать подарок', 'How to sell a gift', '如何出售礼物', '선물 판매 방법'],
    ['Открой «Мои подарки» и нажми «Продать» у нужного подарка — маркет выкупит его за 92% текущей цены, деньги придут на баланс мгновенно.', 'Open "My gifts" and tap "Sell" on the gift — the market will buy it at 92% of the current price, and the money will be credited instantly.', '打开“我的礼物”，点击礼物上的“出售”——市场将以当前价格的 92% 回购，资金即时到账。', '"내 선물"을 열고 선물의 "판매"를 누르세요. 마켓이 현재 가격의 92%로 매입하고 금액이 즉시 적립됩니다.'],
    ['Хочешь свою цену? Создай оффер и жди покупателя.', 'Want your own price? Create an offer and wait for a buyer.', '想要自己的价格？创建报价并等待买家。', '원하는 가격이 있나요? 오퍼를 만들고 구매자를 기다리세요.'],
    ['Минимальная сумма — 1 TON. Курс фиксируется в момент создания заявки, поэтому итоговая сумма не изменится.', 'Minimum amount — 1 TON. The rate is locked when the request is created, so the final amount will not change.', '最低金额为 1 TON。汇率在创建申请时锁定，因此最终金额不会变化。', '최소 금액은 1 TON입니다. 환율은 신청 생성 시 고정되므로 최종 금액이 변하지 않습니다.'],
    ['Заявка обрабатывается до 24 часов и приходит на карту или по номеру телефона.', 'The request is processed within 24 hours and arrives on the card or by phone number.', '申请将在 24 小时内处理，并发送到银行卡或手机号。', '신청은 24시간 이내에 처리되어 카드나 전화번호로 지급됩니다.'],
    ['Как работают ивенты', 'How events work', '活动如何运作', '이벤트 작동 방식'],
    ['Акции Atlanta Market действуют для всех пользователей мини-приложения. Условия каждой акции указаны в карточке — участвуй и получай TON на баланс.', 'Atlanta Market promotions are available to all mini app users. Each promotion terms are shown on its card — join and receive TON to your balance.', 'Atlanta Market 的活动面向所有小程序用户。每项活动的条款都显示在卡片上——参与即可获得 TON 到余额。', 'Atlanta Market 프로모션은 모든 미니 앱 사용자에게 적용됩니다. 각 프로모션의 조건은 카드에 표시됩니다. 참여하고 TON을 잔액으로 받으세요.'],
    ['Начисления приходят автоматически после выполнения условий.', 'Rewards are credited automatically once the conditions are met.', '满足条件后奖励会自动到账。', '조건을 충족하면 보상이 자동으로 적립됩니다.'],

    /* deals */
    ['Сделки', 'Deals', '交易', '거래'],
    ['Открыть сделки', 'Open deals', '打开交易', '거래 열기'],
    ['Безопасные сделки с гарантом Atlanta', 'Secure deals with Atlanta escrow', '由 Atlanta 担保的安全交易', 'Atlanta 보증이 적용된 안전 거래'],
    ['Активные', 'Active', '进行中', '진행 중'],
    ['Всего', 'Total', '总计', '전체'],
    ['Завершено', 'Closed', '已完成', '완료'],
    ['Назад', 'Back', '返回', '뒤로'],
    ['Обновить', 'Refresh', '刷新', '새로고침'],
    ['Мои сделки', 'My deals', '我的交易', '내 거래'],
    ['Активные сделки', 'Active deals', '进行中的交易', '진행 중인 거래'],
    ['Всего сделок', 'Total deals', '交易总数', '전체 거래'],
    ['Создавайте сделки прямо в приложении, отправляйте ссылку второй стороне и ведите сделку до завершения.', 'Create deals right in the app, send the link to the other party and manage the deal to completion.', '直接在应用中创建交易，把链接发给对方，并跟进交易直至完成。', '앱에서 바로 거래를 만들고 상대방에게 링크를 보내 거래를 완료까지 관리하세요.'],
    ['+ Создать сделку', '+ Create deal', '+ 创建交易', '+ 거래 만들기'],
    ['Все', 'All', '全部', '전체'],
    ['Завершённые', 'Closed', '已完成', '완료됨'],
    ['Сделки хранятся на сервере и доступны в боте', 'Deals are stored on the server and available in the bot', '交易存储在服务器上，并可在机器人中查看', '거래는 서버에 저장되며 봇에서 확인할 수 있습니다'],
    ['Загружаем сделки', 'Loading deals', '正在加载交易', '거래 불러오는 중'],
    ['Подключаемся к серверу Atlanta Market.', 'Connecting to the Atlanta Market server.', '正在连接 Atlanta Market 服务器。', 'Atlanta Market 서버에 연결하는 중입니다.'],
    ['Не удалось загрузить сделки', 'Could not load deals', '无法加载交易', '거래를 불러오지 못했습니다'],
    ['Проверьте соединение и попробуйте снова.', 'Check your connection and try again.', '请检查连接后重试。', '연결을 확인하고 다시 시도하세요.'],
    ['Нет завершённых сделок', 'No closed deals', '没有已完成的交易', '완료된 거래가 없습니다'],
    ['Здесь появятся отменённые сделки.', 'Cancelled deals will appear here.', '已取消的交易会显示在这里。', '취소된 거래가 여기에 표시됩니다.'],
    ['Активных сделок нет', 'No active deals', '没有进行中的交易', '진행 중인 거래가 없습니다'],
    ['Создайте сделку — вторая сторона присоединится по ссылке.', 'Create a deal — the other party will join via the link.', '创建交易——对方将通过链接加入。', '거래를 만들면 상대방이 링크로 참여합니다.'],
    ['Сделок пока нет', 'No deals yet', '还没有交易', '아직 거래가 없습니다'],
    ['Создайте первую сделку прямо в приложении.', 'Create your first deal right in the app.', '直接在应用中创建第一笔交易。', '앱에서 첫 거래를 만들어 보세요.'],
    ['Сделка не найдена', 'Deal not found', '未找到交易', '거래를 찾을 수 없습니다'],
    ['Сумма', 'Amount', '金额', '금액'],
    ['Предмет', 'Item', '物品', '물품'],
    ['Тип', 'Type', '类型', '유형'],
    ['Ваша роль', 'Your role', '您的角色', '내 역할'],
    ['Продавец', 'Seller', '卖家', '판매자'],
    ['Покупатель', 'Buyer', '买家', '구매자'],
    ['Создана', 'Created', '创建时间', '생성일'],
    ['Статус', 'Status', '状态', '상태'],
    ['Отменена', 'Cancelled', '已取消', '취소됨'],
    ['Активна', 'Active', '进行中', '진행 중'],
    ['Ожидает подтверждения', 'Pending confirmation', '等待确认', '확인 대기 중'],
    ['Ожидается', 'Pending', '待定', '대기 중'],
    ['Детали сделки и ссылка для второй стороны.', 'Deal details and the link for the other party.', '交易详情及给对方链接。', '거래 세부 정보와 상대방용 링크입니다.'],
    ['Поделиться ссылкой', 'Share link', '分享链接', '링크 공유'],
    ['Открыть в боте', 'Open in bot', '在机器人中打开', '봇에서 열기'],
    ['Отменить сделку', 'Cancel deal', '取消交易', '거래 취소'],
    ['Оплата', 'Payment', '付款', '결제'],
    ['Не оплачена', 'Not paid', '未支付', '미결제'],
    ['Подтверждена', 'Confirmed', '已确认', '확인됨'],
    ['Оплатить', 'Pay', '支付', '결제'],
    ['Подтвердить оплату', 'Confirm payment', '确认收款', '결제 확인'],
    ['Оплата отмечена. Ожидайте подтверждения.', 'Payment marked. Wait for confirmation.', '已标记付款，请等待确认。', '결제를 표시했습니다. 확인을 기다리세요.'],
    ['Оплата подтверждена.', 'Payment confirmed.', '付款已确认。', '결제가 확인되었습니다.'],
    ['Передать актив', 'Hand over the asset', '移交资产', '자산 전달'],
    ['Внешние платежи Atlanta Market не проводит: бот фиксирует условия и статус сделки.', 'Atlanta Market does not process external payments: the bot records the deal terms and status.', 'Atlanta Market 不处理外部支付：机器人仅记录交易条件和状态。', 'Atlanta Market은 외부 결제를 처리하지 않습니다. 봇은 거래 조건과 상태만 기록합니다.'],
    ['Новая сделка', 'New deal', '新交易', '새 거래'],
    ['Заполните детали — после создания вы получите ссылку для второй стороны.', 'Fill in the details — after creation you will get a link for the other party.', '填写详情——创建后您将获得给对方链接。', '세부 정보를 입력하세요. 생성 후 상대방용 링크를 받게 됩니다.'],
    ['Я продавец', "I'm the seller", '我是卖家', '저는 판매자입니다'],
    ['Я покупатель', "I'm the buyer", '我是买家', '저는 구매자입니다'],
    ['Тип товара', 'Item type', '物品类型', '물품 유형'],
    ['NFT-подарок', 'NFT gift', 'NFT 礼物', 'NFT 선물'],
    ['Канал или чат', 'Channel or chat', '频道或聊天', '채널 또는 채팅'],
    ['Звёзды', 'Stars', '星星', '스타'],
    ['NFT-username', 'NFT username', 'NFT 用户名', 'NFT 사용자명'],
    ['Другое', 'Other', '其他', '기타'],
    ['Например, 25', 'For example, 25', '例如 25', '예: 25'],
    ['Предмет сделки', 'Deal item', '交易物品', '거래 물품'],
    ['Например: Plush Pepe #1234', 'For example: Plush Pepe #1234', '例如：Plush Pepe #1234', '예: Plush Pepe #1234'],
    ['Сделка появится в боте и в разделе «Мои сделки». Ссылку можно отправить покупателю или продавцу.', 'The deal will appear in the bot and in "My deals". You can send the link to the buyer or seller.', '交易将出现在机器人和“我的交易”中。您可以把链接发给买家或卖家。', '거래는 봇과 "내 거래"에 표시됩니다. 링크를 구매자나 판매자에게 보낼 수 있습니다.'],
    ['Создать сделку', 'Create deal', '创建交易', '거래 만들기'],
    ['Отмена', 'Cancel', '取消', '취소'],
    ['Укажите сумму сделки', 'Enter the deal amount', '请输入交易金额', '거래 금액을 입력하세요'],
    ['Опишите предмет сделки', 'Describe the deal item', '请描述交易物品', '거래 물품을 설명하세요'],
    ['Создаём сделку…', 'Creating the deal…', '正在创建交易…', '거래 생성 중…'],
    ['Сделка успешно создана!', 'Deal created successfully!', '交易创建成功！', '거래가 성공적으로 생성되었습니다!'],
    ['Детали сделки', 'Deal details', '交易详情', '거래 세부 정보'],
    ['К моим сделкам', 'My deals', '我的交易', '내 거래'],
    ['Отправьте ссылку второй стороне — она откроет сделку в боте и сможет присоединиться.', 'Send the link to the other party — it will open the deal in the bot and let them join.', '把链接发给对方——对方可在机器人中打开交易并加入。', '상대방에게 링크를 보내세요. 봇에서 거래를 열고 참여할 수 있습니다.'],
    ['Сделка получит статус «Отменена». Внешний платёж ботом не возвращается.', 'The deal will be marked "Cancelled". The bot does not refund external payments.', '交易将标记为“已取消”。机器人不会退还外部支付。', '거래 상태가 "취소됨"으로 변경됩니다. 봇은 외부 결제를 환불하지 않습니다.'],
    ['Да, отменить', 'Yes, cancel', '是，取消', '예, 취소'],
    ['Оставить сделку', 'Keep deal', '保留交易', '거래 유지'],
    ['Сделка', 'Deal', '交易', '거래'],
    ['Подарки Telegram и коллекционные номера. Сделки — с гарантом Atlanta.', 'Telegram gifts and collectible numbers. Deals secured by Atlanta.', 'Telegram 礼物和收藏号码。交易由 Atlanta 担保。', 'Telegram 선물과 컬렉션 번호. Atlanta가 보증하는 거래.'],
    ['Сделка фиксируется на сервере Atlanta и доступна в боте. Расчёты стороны проводят напрямую.', 'The deal is recorded on the Atlanta server and available in the bot. The parties settle directly.', '交易记录在 Atlanta 服务器上，并可在机器人中查看。双方直接结算。', '거래는 Atlanta 서버에 기록되며 봇에서 확인할 수 있습니다. 정산은 당사자끼리 직접 진행합니다.'],
    ['Как работает сделка?', 'How does a deal work?', '交易如何运作？', '거래는 어떻게 진행되나요?'],
    ['Вы создаёте сделку в приложении или в боте, отправляете ссылку второй стороне. Вторая сторона открывает ссылку, присоединяется — и сделка становится активной.', 'You create a deal in the app or the bot and send the link to the other party. They open the link and join — the deal becomes active.', '您在应用或机器人中创建交易，把链接发给对方。对方打开链接并加入后，交易即生效。', '앱이나 봇에서 거래를 만들고 상대방에게 링크를 보냅니다. 상대방이 링크를 열고 참여하면 거래가 활성화됩니다.'],
    ['Где хранятся сделки?', 'Where are deals stored?', '交易存储在哪里？', '거래는 어디에 저장되나요?'],
    ['На сервере Atlanta Market. Бот и мини-приложение показывают одни и те же сделки и статусы.', 'On the Atlanta Market server. The bot and the mini app show the same deals and statuses.', '存储在 Atlanta Market 服务器上。机器人和小程序显示相同的交易和状态。', 'Atlanta Market 서버에 저장됩니다. 봇과 미니 앱은 동일한 거래와 상태를 표시합니다.'],
    ['Проводит ли Atlanta платежи?', 'Does Atlanta process payments?', 'Atlanta 处理支付吗？', 'Atlanta가 결제를 처리하나요?'],
    ['Нет. Приложение фиксирует условия и статус сделки, а расчёты стороны проводят напрямую. Внешний платёж бот не возвращает.', 'No. The app records the deal terms and status, and the parties settle directly. The bot does not refund external payments.', '不。应用只记录交易条件和状态，双方直接结算。机器人不退还外部支付。', '아니요. 앱은 거래 조건과 상태만 기록하며 정산은 당사자끼리 직접 진행합니다. 봇은 외부 결제를 환불하지 않습니다.'],
    ['Редкие номера +888 с красивыми комбинациями цифр. Нажми на карточку — создай сделку по номеру.', 'Rare +888 numbers with beautiful digit combinations. Tap a card to create a deal for the number.', '稀有的 +888 号码，数字组合精美。点击卡片即可为该号码创建交易。', '아름다운 숫자 조합의 희귀 +888 번호. 카드를 눌러 번호 거래를 만드세요.'],
    ['После завершения сделки подарки и номера появятся здесь.', 'Gifts and numbers will appear here once a deal is completed.', '交易完成后，礼物和号码会显示在这里。', '거래가 완료되면 선물과 번호가 여기에 표시됩니다.'],
    ['Сначала привяжите кошелёк', 'Connect your wallet first', '请先连接钱包', '먼저 지갑을 연결하세요'],
    ['Пополнение баланса доступно только после подключения TON кошелька через TON Connect.', 'Balance top-up is available only after connecting a TON wallet via TON Connect.', '仅通过 TON Connect 连接 TON 钱包后才能充值余额。', 'TON Connect로 TON 지갑을 연결한 후에만 잔액을 충전할 수 있습니다.'],
    ['Привязать TON кошелёк', 'Connect TON wallet', '连接 TON 钱包', 'TON 지갑 연결'],
    ['Позже', 'Later', '稍后', '나중에'],
    ['Это защита от пополнения без подтверждённого кошелька.', 'This prevents top-ups without a verified wallet.', '这可以防止在未验证钱包的情况下充值。', '확인된 지갑 없이 충전하는 것을 방지합니다.'],
    ['Сумма зачисляется на баланс Atlanta Market после подтверждения привязанного кошелька.', 'The amount is credited to your Atlanta Market balance after the connected wallet is confirmed.', '确认已连接的钱包后，金额将计入 Atlanta Market 余额。', '연결된 지갑이 확인되면 금액이 Atlanta Market 잔액에 충전됩니다.'],
    ['TON Connect недоступен', 'TON Connect is unavailable', 'TON Connect 不可用', 'TON Connect를 사용할 수 없습니다'],
    ['Не удалось загрузить TON Connect. Проверьте соединение и попробуйте ещё раз.', 'Could not load TON Connect. Check your connection and try again.', '无法加载 TON Connect。请检查网络连接后重试。', 'TON Connect를 불러오지 못했습니다. 연결을 확인하고 다시 시도하세요.'],
    ['Повторить', 'Retry', '重试', '다시 시도'],
    ['Закрыть', 'Close', '关闭', '닫기'],
    ['TON кошелёк подключён', 'TON wallet connected', 'TON 钱包已连接', 'TON 지갑이 연결되었습니다'],
    ['Управление кошельком', 'Manage wallet', '管理钱包', '지갑 관리'],
    ['Отключить кошелёк можно в окне TON Connect.', 'You can disconnect the wallet in the TON Connect window.', '您可以在 TON Connect 窗口中断开钱包。', 'TON Connect 창에서 지갑 연결을 해제할 수 있습니다.'],
    ['Подключить TON кошелёк', 'Connect TON wallet', '连接 TON 钱包', 'TON 지갑 연결'],
    ['Привязка проходит через TON Connect. Поддерживаются Tonkeeper, MyTonWallet, Telegram Wallet и другие кошельки.', 'Connection goes through TON Connect. Tonkeeper, MyTonWallet, Telegram Wallet and other wallets are supported.', '通过 TON Connect 连接。支持 Tonkeeper、MyTonWallet、Telegram Wallet 等钱包。', 'TON Connect를 통해 연결합니다. Tonkeeper, MyTonWallet, Telegram Wallet 등 다양한 지갑을 지원합니다.'],
    ['Подключить через TON Connect', 'Connect via TON Connect', '通过 TON Connect 连接', 'TON Connect로 연결'],
    ['Atlanta Market получает только адрес кошелька. Seed-фраза не запрашивается.', 'Atlanta Market only receives the wallet address. The seed phrase is never requested.', 'Atlanta Market 仅获取钱包地址，绝不会索要助记词。', 'Atlanta Market는 지갑 주소만 받으며 시드 문구는 요청하지 않습니다.'],
    ['Обновить', 'Refresh', '刷新', '새로고침'],
    ['Подключи кошелёк, чтобы пополнять баланс и выводить TON. Seed-фраза не запрашивается.', 'Connect a wallet to top up your balance and withdraw TON. The seed phrase is never requested.', '连接钱包以充值余额和提取 TON。绝不会索要助记词。', '지갑을 연결하여 잔액을 충전하고 TON을 출금하세요. 시드 문구는 요청하지 않습니다.'],
    ['Привязать через TON Connect', 'Connect via TON Connect', '通过 TON Connect 连接', 'TON Connect로 연결'],
    ['Баланс кошелька', 'Wallet balance', '钱包余额', '지갑 잔액'],
    ['Пополнение зачисляется на баланс Atlanta Market. Кошелёк привязан через TON Connect.', 'The top-up is credited to your Atlanta Market balance. The wallet is connected via TON Connect.', '充值将计入 Atlanta Market 余额。钱包已通过 TON Connect 连接。', '충전 금액은 Atlanta Market 잔액에 반영됩니다. 지갑은 TON Connect로 연결되어 있습니다.'],
    ['Пополнение доступно только после привязки TON кошелька через TON Connect.', 'Top-up is available only after connecting a TON wallet via TON Connect.', '仅通过 TON Connect 连接 TON 钱包后才能充值。', 'TON Connect로 TON 지갑을 연결한 후에만 충전할 수 있습니다.'],
    ['Привязать кошелёк', 'Connect wallet', '连接钱包', '지갑 연결'],
    ['Привяжи TON кошелёк', 'Connect your TON wallet', '连接你的 TON 钱包', 'TON 지갑을 연결하세요'],
    ['Мы запрашиваем только адрес кошелька. Seed-фраза и приватные ключи не нужны.', 'We only request the wallet address. No seed phrase or private keys are needed.', '我们只请求钱包地址，不需要助记词或私钥。', '지갑 주소만 요청합니다. 시드 문구나 개인 키는 필요하지 않습니다.'],
    ['Баланс кошелька обновляется', 'Wallet balance is updating', '钱包余额正在更新', '지갑 잔액을 업데이트하는 중입니다'],
    ['Пополнить с кошелька', 'Top up from wallet', '从钱包充值', '지갑에서 충전'],
    ['Вывести на кошелёк', 'Withdraw to wallet', '提现到钱包', '지갑으로 출금'],
    ['На кошельке нет средств', 'No funds in the wallet', '钱包中没有资金', '지갑에 자금이 없습니다'],
    ['Отправить оффер', 'Send offer', '发送报价', '오퍼 보내기'],
    ['Ваша сумма, TON', 'Your amount, TON', '您的金额，TON', '금액, TON'],
    ['Цена маркета', 'Market price', '市场价格', '마켓 가격'],
    ['Оффер на покупку', 'Buy offer', '求购报价', '구매 오퍼'],
    ['Оффер на продажу', 'Sell offer', '出售报价', '판매 오퍼'],
    ['Покупка сразу переносит подарок в «Мои подарки». Оффер сохраняется в разделе «Офферы».', 'The purchase moves the gift to "My gifts" right away. The offer is saved in "Offers".', '购买后礼物会立即进入“我的礼物”。报价会保存在“报价”中。', '구매하면 선물이 즉시 "내 선물"로 이동합니다. 오퍼는 "오퍼"에 저장됩니다.'],
    ['Покупка сразу переносит номер в «Мои подарки». Оффер сохраняется в разделе «Офферы».', 'The purchase moves the number to "My gifts" right away. The offer is saved in "Offers".', '购买后号码会立即进入“我的礼物”。报价会保存在“报价”中。', '구매하면 번호가 즉시 "내 선물"로 이동합니다. 오퍼는 "오퍼"에 저장됩니다.'],
    ['Оффер появится в разделе «Офферы» и будет активен, пока вы его не отмените. Средства не списываются.', 'The offer will appear in "Offers" and stays active until you cancel it. No funds are charged.', '报价将显示在“报价”中，并在您取消前一直有效。不会扣除资金。', '오퍼는 "오퍼"에 표시되며 취소할 때까지 유지됩니다. 자금은 차감되지 않습니다.'],
    ['Подарок уже в инвентаре', 'Gift already in inventory', '礼物已在库存中', '선물이 이미 인벤토리에 있습니다'],
    ['Этот подарок уже в вашей коллекции.', 'This gift is already in your collection.', '这个礼物已在您的收藏中。', '이 선물은 이미 컬렉션에 있습니다.'],
    ['Этот номер уже в вашей коллекции.', 'This number is already in your collection.', '这个号码已在您的收藏中。', '이 번호는 이미 컬렉션에 있습니다.']
  ];

  /* [regex, en, zh, ko] — $1, $2 are preserved */
  var RULES = [
    [/^Сделка #(\d+)$/, 'Deal #$1', '交易 #$1', '거래 #$1'],
    [/^Отменить сделку #(\d+)\?$/, 'Cancel deal #$1?', '取消交易 #$1？', '거래 #$1 취소?'],
    [/^Сделка #(\d+) отменена$/, 'Deal #$1 cancelled', '交易 #$1 已取消', '거래 #$1 취소됨'],
    [/^Сделка #(\d+) · (.+)$/, 'Deal #$1 · $2', '交易 #$1 · $2', '거래 #$1 · $2'],
    [/^Сделка #(\d+) в Atlanta Market$/, 'Deal #$1 in Atlanta Market', 'Atlanta Market 交易 #$1', 'Atlanta Market 거래 #$1'],
    [/^Не удалось отметить оплату: (.*)$/, 'Could not mark the payment: $1', '无法标记付款：$1', '결제를 표시하지 못했습니다: $1'],
    [/^Не удалось подтвердить оплату: (.*)$/, 'Could not confirm the payment: $1', '无法确认付款：$1', '결제를 확인하지 못했습니다: $1'],
    [/^Показано (\d+) из (\d+)$/, 'Showing $1 of $2', '已显示 $1 / $2', '$2개 중 $1개 표시'],
    [/^(\d[\d\s]*)\sномеров$/, '$1 numbers', '$1 个号码', '$1개 번호'],
    [/^от ([\d\s.,]+) TON$/, 'from $1 TON', '起价 $1 TON', '$1 TON부터'],
    [/^Не хватает ([\d.,]+) TON$/, '$1 TON short', '还差 $1 TON', '$1 TON 부족'],
    [/^Баланс пополнен на ([\d.,]+) TON$/, 'Balance topped up by $1 TON', '余额已充值 $1 TON', '잔액에 $1 TON 충전됨'],
    [/^Выведено ([\d.,]+) TON на кошелёк$/, 'Withdrew $1 TON to wallet', '已提现 $1 TON 到钱包', '지갑으로 $1 TON 출금됨'],
    [/^Курс обновлён: (.+)$/, 'Rate updated: $1', '汇率已更新：$1', '환율 업데이트: $1'],
    [/^Скопировано: (.+)$/, 'Copied: $1', '已复制：$1', '복사됨: $1'],
    [/^(.+) привязан · (.+)$/, '$1 connected · $2', '$1 已绑定 · $2', '$1 연결됨 · $2'],
    [/^Продано за ([\d.,]+) TON$/, 'Sold for $1 TON', '已售出 $1 TON', '$1 TON에 판매됨'],
    [/^Оффер выставлен за ([\d.,]+) TON$/, 'Offer listed at $1 TON', '报价已发布：$1 TON', '$1 TON에 오퍼 등록됨'],
    [/^Номер (.+) теперь твой!$/, 'Number $1 is yours!', '号码 $1 属于你了！', '번호 $1이(가) 이제 당신 것입니다!'],
    [/^Подарок отправлен @(.+)$/, 'Gift sent to @$1', '礼物已发送给 @$1', '@$1에게 선물을 보냈습니다'],
    [/^Фильтр: (.+)$/, 'Filter: $1', '筛选：$1', '필터: $1'],
    [/^1 TON = ([\d.,]+) ₽ · CoinGecko$/, '1 TON = $1 ₽ · CoinGecko', '1 TON = $1 ₽ · CoinGecko', '1 TON = $1 ₽ · CoinGecko'],
    [/^≈ ([\d\s.,]+) ₽ · курс ([\d.,]+) ₽$/, '≈ $1 ₽ · rate $2 ₽', '≈ $1 ₽ · 汇率 $2 ₽', '≈ $1 ₽ · 환율 $2 ₽'],
    [/^Купить за ([\d\s.,]+) TON$/, 'Buy for $1 TON', '以 $1 TON 购买', '$1 TON에 구매'],
    [/^Продать за ([\d\s.,]+) TON$/, 'Sell for $1 TON', '以 $1 TON 出售', '$1 TON에 판매'],
    [/^Пополнить на ([\d.,]+) TON$/, 'Top up $1 TON', '充值 $1 TON', '$1 TON 충전'],
    [/^Вывести ([\d.,]+) TON$/, 'Withdraw $1 TON', '提现 $1 TON', '$1 TON 출금'],
    [/^Номер (\+888 .+)$/, 'Number $1', '号码 $1', '번호 $1'],
    [/^Коллекционный номер · (.+)$/, 'Collectible number · $1', '收藏号码 · $1', '컬렉션 번호 · $1'],
    [/^Оффер · (.+)$/, 'Offer · $1', '报价 · $1', '오퍼 · $1'],
    [/^Оффер на покупку · (.+)$/, 'Buy offer · $1', '求购报价 · $1', '구매 오퍼 · $1'],
    [/^Оффер на продажу · (.+)$/, 'Sell offer · $1', '出售报价 · $1', '판매 오퍼 · $1'],
    [/^Недостаточно средств — нужно ([\d.,]+) TON$/, 'Insufficient funds — $1 TON needed', '余额不足——需要 $1 TON', '잔액 부족 — $1 TON 필요'],
    [/^Куплено: (.+)$/, 'Purchased: $1', '已购买：$1', '구매 완료: $1'],
    [/^Номер (\+888 .+) куплен$/, 'Number $1 purchased', '号码 $1 已购买', '번호 $1 구매 완료'],
    [/^Оффер на ([\d.,]+) TON отправлен$/, 'Offer for $1 TON sent', '已发送 $1 TON 的报价', '$1 TON 오퍼를 보냈습니다'],
    [/^(.+) · коллекция$/, '$1 · collection', '$1 · 收藏', '$1 · 컬렉션'],
    [/^Средства перейдут с (.+) на баланс Atlanta Market\.$/, 'Funds will move from $1 to your Atlanta Market balance.', '资金将从 $1 转入 Atlanta Market 余额。', '$1에서 Atlanta Market 잔액으로 자금이 이동합니다.'],
    [/^Средства перейдут с баланса Atlanta Market на (.+)\.$/, 'Funds will move from your Atlanta Market balance to $1.', '资金将从 Atlanta Market 余额转至 $1。', 'Atlanta Market 잔액에서 $1로 자금이 이동합니다.'],
    [/^Мы открыли (.+)\. Подтверди привязку кошелька и вернись в Atlanta Market — привязка завершится автоматически\.$/, 'We opened $1. Confirm the wallet connection and return to Atlanta Market — it will complete automatically.', '我们已打开 $1。请确认钱包绑定并返回 Atlanta Market——绑定将自动完成。', '$1을(를) 열었습니다. 지갑 연결을 확인하고 Atlanta Market로 돌아오세요. 자동으로 완료됩니다.'],
    [/^Подтверди в (.+)$/, 'Confirm in $1', '在 $1 中确认', '$1에서 확인'],
    [/^Открой (.+)$/, 'Open $1', '打开 $1', '$1 열기'],
    [/^Покупка номера (.+)$/, 'Number purchase $1', '购买号码 $1', '번호 구매 $1'],
    [/^Покупка (.+)$/, 'Purchase $1', '购买 $1', '구매 $1'],
    [/^Продажа (.+)$/, 'Sale $1', '出售 $1', '판매 $1'],
    [/^Пополнение с кошелька (.+)$/, 'Top-up from $1', '从 $1 充值', '$1에서 충전'],
    [/^Вывод на (.+)$/, 'Withdrawal to $1', '提现到 $1', '$1로 출금'],
    [/^Вывод (.+) · (.+)$/, 'Withdrawal $1 · $2', '提现 $1 · $2', '출금 $1 · $2'],
    [/^Отправлен (.+)$/, 'Sent $1', '已发送 $1', '$1 전송됨']
  ];

  var DICT = { en: {}, zh: {}, ko: {} };
  for (var i = 0; i < ROWS.length; i++) {
    var r = ROWS[i];
    DICT.en[r[0]] = r[1];
    DICT.zh[r[0]] = r[2];
    DICT.ko[r[0]] = r[3];
  }

  var state = { lang: 'ru' };

  function load() {
    var v = 'ru';
    try { v = localStorage.getItem(KEY) || 'ru'; } catch (e) {}
    return LANGS[v] ? v : 'ru';
  }

  function t(s) {
    if (!s || state.lang === 'ru') return s;
    var d = DICT[state.lang];
    if (Object.prototype.hasOwnProperty.call(d, s)) return d[s];
    for (var i = 0; i < RULES.length; i++) {
      var rule = RULES[i];
      if (rule[0].test(s)) {
        return s.replace(rule[0], state.lang === 'en' ? rule[1] : state.lang === 'zh' ? rule[2] : rule[3]);
      }
    }
    return s;
  }

  var SKIP_TAGS = { SCRIPT: 1, STYLE: 1, NOSCRIPT: 1, TEXTAREA: 1 };
  var ATTRS = ['placeholder', 'aria-label', 'title'];

  function trText(node) {
    var v = node.nodeValue;
    if (!v || !/[\u0400-\u04FF]/.test(v)) return;
    var m = v.match(/^(\s*)([\s\S]*?)(\s*)$/);
    if (!m) return;
    var core = m[2];
    if (!core) return;
    var out = t(core);
    if (out !== core) node.nodeValue = m[1] + out + m[3];
  }

  function trAttrs(el) {
    for (var i = 0; i < ATTRS.length; i++) {
      var a = ATTRS[i];
      if (!el.hasAttribute(a)) continue;
      var v = el.getAttribute(a);
      if (!v) continue;
      var out = t(v);
      if (out !== v) el.setAttribute(a, out);
    }
  }

  function trNode(n) {
    if (n.nodeType === 3) { trText(n); return; }
    if (n.nodeType !== 1) return;
    if (SKIP_TAGS[n.tagName]) return;
    trAttrs(n);
    var c = n.firstChild;
    while (c) { trNode(c); c = c.nextSibling; }
  }

  var observer = null;
  function startObserver() {
    if (observer || !window.MutationObserver) return;
    observer = new MutationObserver(function (muts) {
      for (var i = 0; i < muts.length; i++) {
        var m = muts[i];
        if (m.type === 'childList') {
          for (var j = 0; j < m.addedNodes.length; j++) trNode(m.addedNodes[j]);
        } else if (m.type === 'characterData') {
          trText(m.target);
        } else if (m.type === 'attributes') {
          trAttrs(m.target);
        }
      }
    });
    observer.observe(document.body, {
      subtree: true, childList: true, characterData: true,
      attributes: true, attributeFilter: ATTRS
    });
  }

  function apply() {
    state.lang = load();
    var L = LANGS[state.lang];
    document.documentElement.lang = L.html;
    document.title = TITLES[state.lang];
    trNode(document.body);
    var pill = document.getElementById('langPillTxt');
    if (pill) pill.textContent = L.short;
    var pl = document.getElementById('pLang');
    if (pl) pl.textContent = L.name;
  }

  function set(code) {
    if (!LANGS[code]) code = 'ru';
    try { localStorage.setItem(KEY, code); } catch (e) {}
    try { sessionStorage.setItem(SKIP_KEY, '1'); } catch (e) {}
    location.reload();
  }

  window.I18N = {
    LANGS: LANGS,
    get lang() { return state.lang; },
    locale: function () { return LANGS[state.lang].locale; },
    t: t,
    set: set,
    apply: apply,
    start: function () { apply(); startObserver(); }
  };

  apply();
  startObserver();
})();
