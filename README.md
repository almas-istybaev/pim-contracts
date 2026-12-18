# 📦 PIM Contracts (`pim-contracts`)

Единый источник истины (Single Source of Truth) для контрактов, событий очередей и топологии RabbitMQ между микросервисами.

## Установка

### В режиме локальной разработки:
```bash
pip install -e /path/to/pim-contracts
```

### В Docker / CI / Production:
```bash
pip install "git+ssh://git@github.com/almas-istybaev/pim-contracts.git@v1.15.0"
```

## Правила эволюции схем (SemVer):
1. **Forward Compatibility:** Все схемы поддерживают `extra="ignore"`. Если продюсер добавил новое поле, консьюмер старой версии не падает.
2. **Обязательные значения по умолчанию:** Любые новые поля обязаны иметь дефолтное значение.
3. **Запрет breaking changes:** Переименование или удаление полей допустимо только при повышении мажорной версии (например, v2.0.0).

## Что нового

История 1.5–1.11 — в сообщениях тегов (`git tag -n1`).

### 1.46.0
Обмен продажами и экономикой между сервисами (спека `data-exchange-spec.md` §4, §7б, §7в); всё новое опционально или отдельные сущности, payload 1.45.0 валиден. Новые схемы — в `records/exchange.py`, в `schemas/storefront.schema.json` не входят (кроме `popularity_rank`):
- `MasterProductRecord.popularity_rank: int | None = None` (≥1) — место в своей категории по розничным отгрузкам за 90 дней, 1 = чаще всех; `null` — продаж нет или данных мало. На витрину только ранг, не количества. `cost_price` не добавлялся.
- `SalesByAssortmentRecord` (finance → inventory): `assortment_id`, `code?`, `article?`, `pim_product_id?`, `name`, `period_days` (30/90/365), `period_from` (не раньше 2026-09-01), `orders`, `customers`, `qty` (нетто после возвратов), `revenue`, `cogs`, `gross_profit`, `retail_only`.
- `AssortmentLinkRecord` (inventory → finance): `assortment_id`, `article?`, `status` (`matched` | `unknown_id` | `no_article`), `pim_product_id?`, `slug?`, `category_id?`, `category_name?`, `brand?`, `supplier?`. Матчит только inventory.
- `ProductEconomicsRecord` (inventory → olx/finance, **закрытый**): `product_id`, `slug?`, `title`, `price`, `supplier_price?`, `markup_pct?`, `margin_kzt?`, `orders_90d?`, `qty_90d?`, `gross_profit_90d?`, `gross_profit_365d?`, `in_stock`, `public`. Никогда в публичные API и фиды.
- `ProductMediaUploadResult` (inventory → instagram): `product_id`, `media_id?`, `kind` (`photo` | `video`), `status` (`pending_review` | `processing` | `rejected`), `error?`.

### 1.45.0
Отзыв на заказ: до 3 товаров с фото (магазинный отзыв — по желанию контракта, форма спрашивает только про товары); всё новое опционально или отдельные сущности, payload 1.44.0 валиден:
- `ReviewPhoto` (`url`, `width?`, `height?`, `alt?`); `MasterReviewRecord.photos: list[ReviewPhoto] = []` (наследует и `MasterReviewFeedItem`).
- `MasterStoreReviewRecord`: `id`, `rating` 1–5, `text?` (до 2000), `author_name?` (`null` — показать без имени), `created_at`, `reply_text?`, `reply_at?`, `lang?`. Без JSON-LD. Лента `MasterStoreReviewFeedPage`: `items`, `total`, `page`, `per_page`, `summary: MasterReviewFeedSummary` (только по магазинным), новые сверху по `created_at`.
- `ReviewInvite`: `product_id?` (приглашение на один товар), `product_ids: list[int] = []` (max 3), `products: list[ReviewInviteProduct] = []` (`id`, `name`, `name_kk?`, `slug?`, `photo_url?`), `store_review_expected = False`, `submitted = False`.
- `ReviewSubmission`: `store_review: ReviewSubmissionStore | None = None` (`rating`, `text?`; без него нужен минимум один товарный), `product_reviews: list[ReviewSubmissionProduct] = []` (max 3; `product_id`, `rating`, `text?`, `photo_ids: list[int] = []` max 5; блок без звёзд не отправляется), `anonymous = False` (`true` — имя и город не публикуются), `photo_consent = False`, `lang?`.
- Имя и город берутся из заказа: `ReviewInvite.customer_name?` (только имя, max 40), `customer_city?` (max 60), заполняет inventory; `MasterReviewRecord.author_city?`, `MasterStoreReviewRecord.author_city?`.
- `ReviewPhotoUpload`: `id`, `url` — ответ загрузки фото.
- Метки в один тап: `ReviewTagOption` (`code`, `label`, `label_kk?`, `icon?` — ключ иконки, рисует витрина, `polarity` = `positive` | `negative`, `target` = `store` | `product`); `ReviewInvite.tag_options = []` (4–5★ — positive, 1–3★ — negative); `ReviewSubmissionStore.tags` и `ReviewSubmissionProduct.tags: list[str] = []` (коды, max 8, без дублей); `ReviewTag` (`code`, `label`, `label_kk?`) в `MasterStoreReviewRecord.tags` и `MasterReviewRecord.tags = []`. Отзыв без текста валиден (у товарного `MasterReviewRecord.text` — пустая строка). Набор меток ведёт inventory.
- Новые схемы входят в `schemas/storefront.schema.json`.

### 1.44.0
Общее описание группы вариантов для фидов с одной карточкой на модель (RFC satu 001); payload 1.43.0 валиден:
- `MasterVariantGroup.description`, `.description_kk: str | None`: описание модели без значений осей `axes`; KK пишется сразу по-казахски. `null` — текст не готов или обнулён PIM после смены состава или осей; потребитель тогда берёт описание самого товара.

### 1.43.0
Лента отзывов по магазину, причина отказа при отправке отзыва, автор и рубрика статьи (RFC santeh24.kz 003 и 004); `MasterReviewRecord` не менялся, payload 1.42.0 валиден:
- `MasterReviewFeedItem` (наследует `MasterReviewRecord`) + `product_name: str`, `product_slug: str | None`, `product_photo_url: str | None`.
- `MasterReviewFeedPage`: `items: list[MasterReviewFeedItem]`, `total`, `page` (с 1), `per_page`, `summary: MasterReviewFeedSummary` (`review_count: int`, `rating_value: float | None` — средняя оценка по всем опубликованным, `null` — отзывов нет).
- `ReviewRejectReason` — тело 422 при отправке отзыва: `field: str | None` (`null` — отказ на всю отправку), `code: ReviewRejectCode` = `text_empty` | `text_too_short` | `text_too_long` | `rating_out_of_range` | `content_not_allowed` | `link_invalid`. Новые коды — minor; витрина неизвестный код трактует как общий отказ.
- `MasterArticleRecord` (в конце, все `str | None = None`): `author_name`, `author_role`, `author_role_kk`, `rubric`, `rubric_kk`, `rubric_slug` (генерирует PIM). Одна рубрика на статью; страницы автора нет.
- Новые схемы входят в `schemas/storefront.schema.json`.

### 1.42.0
Комната-схема готового комплекта; все новые поля опциональные, payload 1.41.0 остаётся валидным:
- Новая сущность `MasterProductRoom`: `role` (`furniture`|`sink`|`mixer`|`mirror`|`mirror_cabinet`|`toilet`|`bath`|`shower`|`bath_mixer`|`enclosure`), `kind?` (`counter`|`vessel`|`builtin`|`freestanding`), `cutout?` (URL WebP с альфой), `cutout_width?`/`cutout_height?` (px), `width_cm?`/`height_cm?`/`depth_cm?`, `typical: list[width|height|depth] = []`, `finish?` (`chrome`|`black`|`gold`). Размеры — ТОЛЬКО для масштаба схемы, не характеристики; размеры из `typical` нельзя показывать покупателю (характеристики, текст, JSON-LD, фиды, llms-каталог).
- `MasterProductRecord.room: MasterProductRoom | None` (в конце); `null` — товар в комнате не рисуется.
- `MasterBundleSetRecord.room_theme: "light" | "dark" | None` (в конце); `null` — light.
- Экспортируются `MasterProductRoom`, `RoomRole`, `RoomKind`, `RoomFinish`, `RoomDimension`; входит в `schemas/storefront.schema.json`.

### 1.41.0
Собственные отзывы покупателей; все новые поля опциональные или с дефолтом, payload 1.40.0 остаётся валидным:
- Новая сущность `MasterReviewRecord` (+ `ReviewLang` = `ru` | `kk`): `id`, `product_id`, `rating` (int 1–5), `author_name` (только имя, 1–40 символов), `text` (до 2000), `pros?`, `cons?`, `created_at`, `published_at`, `reply_text?`, `reply_at?` (ответ магазина), `lang?`. Экспортируются только одобренные модератором отзывы; телефона и id заказа в DTO нет. Входит в `schemas/storefront.schema.json`.
- `MasterProductRecord.rating_value: float | None` (1 знак, 1.0–5.0; `null` — отзывов нет) и `review_count: int = 0` — для AggregateRating. В `PartnerProductRecord` не входят.

### 1.40.0
Обложка готового комплекта; все поля опциональные, 1.39.0-payload остаётся валидным:
- `MasterBundleSetRecord.image_kind: BundleSetImageKind | None` (в конце) — что лежит в `image`: `cover` — обложка дизайнера 4:5, 1080×1350, зона цены y 878–1350 сплошная `#0B1F44`, без цен; `product` — фото товара. `null` — витрина сравнивает `image` с фото товаров набора. `BundleSetImageKind` экспортируется из `pim_contracts`.
- `MasterBundleSetRecord.cover_story: str | None` — та же обложка 9:16, 1080×1920, зона цены y 1344–1920, абсолютный URL.
- `MasterBundleSetTranslation.image` / `.cover_story` — казахские обложки 4:5 и 9:16; `null` — витрина рисует казахский баннер из фото товаров.
- Уточнено описание `tier`: `null` — набор вне уровней, на главной и в `/komplekty` не показывается.

### 1.39.0
Новая сущность — статья раздела «Гид покупателя» (`santeh24.kz/guide`), существующие схемы не тронуты:
- `MasterArticleRecord` (+ `ArticleStatus` = `draft` | `published`): `id`, `slug` (генерирует PIM), `status`, `title`, `meta_title?`, `meta_description?`, `lead` (ответ первым абзацем), `body_md` (Markdown), `cover_image_url?`, `cover_alt?`, `category_ids`, `product_ids`, `published_at?`, `updated_at`; казахские `title_kk`, `meta_title_kk`, `meta_description_kk`, `lead_kk`, `body_md_kk` — `null`, пока не переведено. Витрина выводит только `published`. Входит в `schemas/storefront.schema.json`.

### 1.38.0
Уровень готового комплекта (переключатель «Эконом / Стандарт / Комфорт» на витрине) — опциональное поле, payload 1.37.0 валиден:
- `MasterBundleSetRecord.tier: BundleSetTier | None` (в конце) — `economy` (Эконом), `standard` (Стандарт), `comfort` (Комфорт); одно значение на набор, ставит контент-менеджер. `null` — набор вне переключателя. Внутри уровня витрина сортирует по цене. Новые значения — minor; витрина пропускает набор с неизвестным уровнем. `BundleSetTier` экспортируется из `pim_contracts`.

### 1.37.0
Поисковые запросы для маркетплейсов (Satu `<keywords>`) — опциональные поля, payload 1.36.0 валиден:
- `MasterProductRecord.search_keywords: list[str] | None` (в конце) — запросы по конкретному товару на русском, около 5–15, без «купить/цена/город». Заполняет генератор PIM из фактов товара (тип, бренд, модель, размер, форма), контент-менеджер проверяет в админке. В `PartnerProductRecord` не входит.
- `MasterProductTranslation.search_keywords: list[str] | None` (в конце) — то же на языке перевода; казахский пишется сразу по-казахски от фактов, не переводом с русского. Класс перевода общий с `PartnerProductRecord.translations`, поэтому kk-запросы видны партнёру, если inventory не оставит их `null` в Partner API.
- `MasterCategoryRecord.search_keywords: list[str] | None` (в конце) — синонимы типа товара категории на русском («душевой бокс», «кабина для душа»). Витрина склеивает их с брендом, моделью и размером товара.
- `null` — «не готово»: витрина собирает запросы только из фактов. Пустой список и `null` различаются.

### 1.36.0
Метки «Новинка» и «Снова в наличии» — опциональные поля, payload 1.35.0 валиден:
- `MasterProductRecord.in_stock_since: datetime | None` (после `out_of_stock_since`) — UTC-момент начала текущего периода в наличии, пара к `out_of_stock_since`. Ставится, только когда товар вернулся в наличие после периода без наличия не короче 14 дней; более короткие провалы — дрожание стока в фидах, дату не меняют. Витрина ставит от него метку «Снова в наличии». `null` — товара нет в наличии, он не возвращался или дата неизвестна.
- `MasterProductRecord.listed_at: datetime | None` (в конце) — UTC-момент, когда Golden Record впервые стал публичным на витрине. Витрина ставит от него метку «Новинка». Задним числом не заполняется: у товаров, опубликованных до 1.36.0, `null`.
- Потребители не выдумывают даты. Оба поля в `PartnerProductRecord` не входят.

### 1.35.0
Дата начала отсутствия товара — опциональное поле, payload 1.34.0 валиден:
- `MasterProductRecord.out_of_stock_since: datetime | None` (в конце) — UTC-момент, с которого у товара нет остатка. Витрина считает от него дни без остатка (noindex после 30 дней). `null` — товар в наличии или дата неизвестна; потребители не выдумывают дату. В `PartnerProductRecord` не входит (там нет стока).

### 1.29.0
Листинг: размер на плитке и порядок фильтров от PIM — только опциональные поля, payload 1.28.0 валиден:
- `MasterProductRecord.size_label: str | None` (в конце) — ключевой размер для плитки («170×70 см»), PIM собирает из размерных атрибутов категории; одинаков для всех языков; `null` — у категории нет размерных атрибутов или у товара не хватает значения. В `PartnerProductRecord` не входит.
- `MasterCategoryRecord.filter_order: list[str]` (в конце, по умолчанию `[]`) — коды атрибутов, чьи фильтры идут первыми и в этом порядке, уже с наследованием (ближайшая категория с непустым списком); зарезервированный код `price` ставит фильтр цены; остальные фильтры — после, в обычном порядке; неизвестные коды пропускать.

### 1.28.0
Посадочные «бренд × категория» — новые DTO и опциональное поле, payload 1.27.0 валиден:
- `MasterProductRecord.brand_slug: str | None` (в конце) — стабильный slug бренда от PIM, ссылка с карточки на страницу бренда; `null` — нет бренда.
- `MasterBrandPageRecord` — ответ `GET /api/v1/integrations/santeh24/brand-pages` (список): `brand`, `brand_slug`, `previous_brand_slugs` (301, по умолчанию `[]`), `category_slug` (листовая), `slug` (`brand-<brand_slug>`), `product_count` (опубликованные, вкл. «нет в наличии»), `in_stock_count`, `price_min`/`price_max` (в наличии, `null` если нет), `indexable` (`false` → noindex и не в sitemap), `h1`, `seo_title`, `seo_description`, `translations{kk: MasterBrandPageTranslation{h1, seo_title, seo_description}}`. Маршрут витрины: `/catalog/<category_slug>/<slug>/`.
- `brand_slug` в `PartnerProductRecord` не входит. `MasterBrandPageRecord` попадает в `schemas/storefront.schema.json`.

### 1.27.0
Группы вариантов товара (чипы размер/сторона/монтаж/цвет на карточке) — только новые DTO и опциональное поле, payload 1.26.0 валиден:
- `MasterProductRecord.variant_group: MasterVariantGroup | None` (в конце) — `null`, если у товара нет подтверждённых вариантов.
- `MasterVariantGroup{id, axes, members}`: группу собирает PIM, подтверждает контент-менеджер; у каждого члена своя карточка и canonical. Цена и остаток членов здесь не дублируются — брать из их собственных записей.
- `MasterVariantAxis{code, label, label_kk}` — оси в порядке показа; `code`: `size`, `side`, `mount`, `color` — список открытый, неизвестную ось потребитель пропускает.
- `MasterVariantMember{product_id, slug, values, values_kk}` — сам товар входит в `members`; `values` — `код оси → значение` (RU), `values_kk` падает на `values`; член, которого нет в выгрузке, пропускать.

### 1.22.0
Поиск товаров — новые DTO, существующие записи не менялись.
- `SearchResponse{query, mode: "hybrid" | "lexical", hits}` и `SearchHit{id, score, match: "exact" | "lexical" | "semantic" | "hybrid"}` — ответ `GET /api/v1/integrations/santeh24/search` в inventory. Витрина рендерит товары из своего кэша в порядке `hits`, id вне кэша пропускает. Попадают в `schemas/storefront.schema.json`.
- `ServiceSummary{service, version, generated_at, items, status}`, `SummaryItem{key, label, value, level, url}`, `SummaryStatus{key, label, level, at, value}` — ответ `GET /internal/summary` каждого сервиса для консоли владельца (my.santeh24.kz). `level`: `ok | info | warn | danger`; подписи, пороги и ссылки задаёт сервис, консоль только рисует. В `schemas/storefront.schema.json` не входят.

### 1.21.0
Рекомендации (связи и компаньоны категорий) — только опциональные поля и DTO, payload 1.20.0 валиден. Значения `RelationType` не менялись.
- `MasterProductRelation.kind: "manual" | "rule" | None` — кто создал связь (`None` = manual, продюсер до 1.21.0); `score: float | None` (0..1, у manual 1.0); `reason: list[str]` — коды причин (`same_width`, `same_series`, `same_finish`, `same_color`, `same_brand`, `fits_length`, `price_tier`), неизвестные коды игнорировать.
- `MasterProductRecord.related` — сначала ручные, потом сгенерированные по убыванию `score`.
- Новый `MasterCategoryCompanion` (`category_id`, `category_slug`, `relation_type`, `priority ≥ 1`).
- `MasterCategoryRecord.companions: list[MasterCategoryCompanion]` (уже с наследованием, по `priority`) и `substitute_group: str | None` (группа взаимозаменяемых категорий, с наследованием). Фильтры компаньонов по атрибутам не публикуются.

### 1.20.0
- `MasterCategoryRecord.cutout: str | None` (после `photo`) — публичный URL (CDN) прозрачного 3D-рендера типового товара категории: без фона, ~1:1, обрезан по краям, WebP/PNG с альфой. Загружает контент-менеджер в админке inventory, медиа общее для всех языков. `null` — не загружен, витрина показывает `photo`. Нужен рельсу «Каталог» на главной santeh24.kz.

### 1.19.0
Скидка за комплект — только новые опциональные поля и DTO, payload 1.18.0 валиден:
- `MasterCategoryRecord.bundle_role: str | None` — ключ роли, заданный на самой категории (наследование считает PIM).
- `MasterProductRecord.bundle: MasterProductBundle | None` = `{ role: str | None, max_percent: int 0–100 }` — роль уже с учётом наследования категорий; `max_percent` inventory считает из маржи (себестоимость не публикуется). Розничные данные: в `PartnerProductRecord` нет.
- `BundleRules` = `{ enabled, tiers: [BundleTier{roles, percent}], roles: [BundleRole{key, name, name_kk, min_price}] }` — опубликованное правило; витрина считает скидку сама.
- `MasterBundleSetRecord` = `{ slug, name, translations: {kk: {name}}, image, product_ids }` — готовые комплекты из админки inventory.
- Неизвестная роль у потребителя = аксессуар. `schemas/storefront.schema.json` теперь включает `BundleRules` и `MasterBundleSetRecord`.

### 1.18.0
JSON Schema витринных записей (`MasterProductRecord`, `MasterCategoryRecord`, режим serialization) публикуется в каждом теге: `schemas/storefront.schema.json`, ключ `x-pim-contracts-version` — версия пакета. Публичный URL: `https://raw.githubusercontent.com/almas-istybaev/pim-contracts/vX.Y.Z/schemas/storefront.schema.json`. Схемы DTO не менялись.
- После правки моделей или версии: `.venv/bin/python scripts/storefront_schema.py`; `tests/test_storefront_schema.py` падает, если файл устарел.

### 1.16.0
Слияние дублей товаров — новое опциональное поле в `MasterProductRecord` и `PartnerProductRecord` (после `previous_slugs`):
- `merged_ids: list[int]` (по умолчанию `[]`) — id дублей, слитых в эту карточку; витрина отвечает 301 с URL по id дубля на эту карточку.
- Slug-и дубля (его `slug` и `previous_slugs`) PIM дописывает в `previous_slugs` оставшейся карточки — 301 по ним витрина уже делает (1.5.0).

### 1.15.0
Розница поставщика для конечного покупателя (с его сайта) в событиях фида — новые опциональные поля в `CanonicalProductFeedEvent` и `ProductStockUpdateEvent` (`ProductPriceUpdateEvent` не изменился):
- `supplier_retail_price: Decimal | None` (≥0) — не закупка и не `raw_price`; `null` = неизвестно, а не «сбросить».
- `supplier_retail_source: str | None` — откуда цена (`site`, `kaspi_feed`, …).
- `supplier_retail_observed_at: datetime | None` — UTC-время наблюдения; consumer отбрасывает устаревшие значения.

### 1.14.0
Новые DTO Partner API (inventory отдаёт внешним магазинам-партнёрам, первый — adilux.kz); существующие схемы не изменились:
- `PartnerProductRecord` — контент карточки: поля `MasterProductRecord` в том же порядке без `price`, `price_updated_at`, `cost_price`, `stock`, `stock_quantity`.
- `PartnerOfferRecord` — наше оптовое предложение: `product_id`, `wholesale_price` (ручная оптовая цена, `null` если не задана), `currency` (`KZT`), `available_qty` (≥0), `lead_time_days`, `updated_at`.

### 1.13.0
- `MasterCategoryRecord.previous_slugs: list[str]` (по умолчанию `[]`) — прошлые slug категории; витрина отвечает на них 301 на текущий `slug`. По образцу `MasterProductRecord.previous_slugs` (1.5.0).
- Уточнено описание `MasterCategoryRecord.slug`: при переименовании не меняется, админ может сменить вручную.

### 1.12.0
- Именованные типы `TranslationStatus`, `AttributeGroup`, `AttributeSection`, `RelationType` экспортируются из `pim_contracts`: потребители импортируют их вместо собственных `Literal`. Значения не изменились.
- `cost_price` и `ProductPriceUpdateEvent` помечены: PLP их не публикует, оставлены для совместимости v1.x.
- `SCHEMA_VERSION` — версия формата событий, не версия пакета; остаётся `1.0.0`.

### 1.4.0
Только опциональные поля (`None` по умолчанию), старый JSON без них валиден:
- `MasterCharacteristicRecord`: `code`, `group` (`"base" | "category"`), `unit`, `numeric_value`.
- `MasterProductRecord`: `shipping_dimension_unit`, `shipping_weight_unit`, `seo_title`, `seo_description`.
