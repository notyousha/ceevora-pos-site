"""Search landing pages (one per business type, feature and the ZATCA guide), English + Arabic.
Run after build.py:  python build.py && python pages.py
Writes <slug>/index.html and ar/<slug>/index.html, adds the links to both home footers,
and refreshes the page list in sitemap.xml and llms.txt. Only claims that the home page already makes."""
import html, json, re
from PIL import Image
from pathlib import Path

SITE = "https://ceevora.com/"
AR_W = (960, 1600, 2400)
E = lambda s: html.escape(s, quote=True)

# key, slug, screenshot, group  ->  per-language: title, desc, h1, lead, points [(h3, p)], faq [(q, a)]
PAGES = [
 ("cafe", "cafe-pos", "terminal", "type", {
  "en": dict(nav="Cafés", title="Café POS System in Saudi Arabia | Ceevora POS",
   desc="Café point of sale for Saudi Arabia: fast counter checkout, combos and offers, recipes that deduct ingredients, offline sales and VAT reports. Arabic and English.",
   h1="POS system for cafés in Saudi Arabia",
   lead="Serve the morning queue fast, keep every branch on the same menu and prices, and see what sold by the hour. Ceevora POS runs on Windows and Android tills in Arabic and English.",
   points=[("Fast counter checkout", "Menu buttons and barcode scanning, held orders, discounts and split payments. Accept cash and supported mada, Visa, Mastercard and digital wallet payments."),
           ("Combos, offers and shop menus", "Build combos and promotions, and give each branch its own menu and prices from one console."),
           ("Recipes that use up stock", "When Inventory is enabled and a drink has a recipe, every sale deducts its milk, beans and cups in the units you set."),
           ("Keeps selling offline", "If the internet drops, supported counter sales are saved on the till and sync to the cloud when the connection returns."),
           ("Sales by hour and cashier", "Compare sales by shop, hour, terminal, cashier, product and category, then export daily sales and VAT reports.")],
   faq=[("Can each café branch have its own menu?", "Yes. Configure menus by shop, track stock by location and compare branches in the management console."),
        ("Which payment methods can a café accept?", "Cash and supported mada, Visa, Mastercard and digital wallet payments, depending on your payment terminal and provider.")]),
  "ar": dict(nav="المقاهي", title="نظام كاشير للمقاهي في السعودية | سيڤورا POS",
   desc="نظام نقاط بيع للمقاهي في السعودية: دفع سريع على الكاونتر، كومبو وعروض، وصفات تخصم المكونات، بيع دون اتصال وتقارير ضريبة القيمة المضافة. بالعربية والإنجليزية.",
   h1="نظام كاشير للمقاهي في السعودية",
   lead="اخدم طابور الصباح بسرعة، ووحّد القائمة والأسعار في كل الفروع، واعرف ما بِيع في كل ساعة. يعمل سيڤورا POS على أجهزة ويندوز وأندرويد بالعربية والإنجليزية.",
   points=[("دفع سريع على الكاونتر", "أزرار القائمة وقراءة الباركود، تعليق الطلبات، الخصومات وتقسيم الدفع. اقبل النقد ومدى وفيزا وماستركارد والمحافظ الرقمية المدعومة."),
           ("كومبو وعروض وقوائم لكل فرع", "أنشئ الكومبو والعروض، وامنح كل فرع قائمته وأسعاره من لوحة واحدة."),
           ("وصفات تخصم المخزون", "عند تفعيل المخزون ووجود وصفة للمشروب، يخصم كل بيع الحليب والبن والأكواب بالوحدات التي تحددها."),
           ("يستمر البيع دون اتصال", "إذا انقطع الإنترنت تُحفظ مبيعات الكاونتر المدعومة على الجهاز وتُزامَن مع السحابة عند عودة الاتصال."),
           ("المبيعات حسب الساعة والكاشير", "قارن المبيعات حسب الفرع والساعة والجهاز والكاشير والمنتج والفئة، وصدّر تقارير المبيعات اليومية وضريبة القيمة المضافة.")],
   faq=[("هل يمكن لكل فرع من المقهى أن تكون له قائمته الخاصة؟", "نعم. اضبط القوائم لكل فرع، وتتبع المخزون حسب الموقع، وقارن الفروع في لوحة الإدارة."),
        ("ما طرق الدفع التي يقبلها المقهى؟", "النقد ومدى وفيزا وماستركارد والمحافظ الرقمية المدعومة، بحسب جهاز الدفع ومزوّد الخدمة.")])}),
 ("restaurant", "restaurant-pos", "transaction_history", "type", {
  "en": dict(nav="Restaurants", title="Restaurant POS System in Saudi Arabia | Ceevora POS",
   desc="Restaurant point of sale for Saudi Arabia: held orders, split payments, delivery-provider orders, manager approval for refunds, inventory and VAT reports.",
   h1="Restaurant POS system for Saudi Arabia",
   lead="Hold orders, split the bill, take delivery-app orders from enabled providers and keep refunds under a manager's eye. One system from the till to the general ledger.",
   points=[("Held orders and split payments", "Park an order, come back to it, split payment across methods and process returns."),
           ("Delivery orders in one inbox", "Receive orders from enabled delivery providers after provider activation, store setup and product mapping."),
           ("Approvals for refunds and voids", "Cashiers look up a sale and request manager approval, so every reversal has a name on it."),
           ("Stock, recipes and the central kitchen", "Deduct recipe ingredients at checkout, receive finished goods from a central kitchen and track waste."),
           ("Daily journal vouchers", "Payment methods and business events map to your chart of accounts, with store-level daily vouchers that drill down to receipts.")],
   faq=[("Can I receive delivery app orders?", "The delivery inbox supports enabled providers. Provider activation, store configuration and POS product mapping are required."),
        ("How are refunds and voids approved?", "Cashiers can look up a sale and request manager approval. These reversals require an online connection.")]),
  "ar": dict(nav="المطاعم", title="نظام كاشير للمطاعم في السعودية | سيڤورا POS",
   desc="نظام نقاط بيع للمطاعم في السعودية: تعليق الطلبات، تقسيم الدفع، طلبات تطبيقات التوصيل، موافقة المدير على الاسترجاع، المخزون وتقارير ضريبة القيمة المضافة.",
   h1="نظام كاشير للمطاعم في السعودية",
   lead="علّق الطلبات، وقسّم الفاتورة، واستقبل طلبات تطبيقات التوصيل المفعّلة، وأبقِ الاسترجاع تحت إشراف المدير. نظام واحد من الكاشير إلى دفتر الأستاذ العام.",
   points=[("تعليق الطلبات وتقسيم الدفع", "علّق الطلب وعد إليه لاحقًا، وقسّم الدفع بين أكثر من طريقة، وعالج المرتجعات."),
           ("طلبات التوصيل في صندوق واحد", "استقبل طلبات مزوّدي التوصيل المفعّلين بعد تفعيل المزوّد وإعداد الفرع وربط المنتجات."),
           ("موافقات الاسترجاع والإلغاء", "يبحث الكاشير عن البيع ويطلب موافقة المدير، فيكون لكل عملية عكسية مسؤول واضح."),
           ("المخزون والوصفات والمطبخ المركزي", "اخصم مكونات الوصفات عند البيع، واستلم المنتجات الجاهزة من المطبخ المركزي، وتتبع الهدر."),
           ("قيود يومية", "تُربط طرق الدفع وأحداث العمل بدليل الحسابات، مع قيود يومية لكل فرع تصل حتى الإيصال.")],
   faq=[("هل يمكنني استقبال طلبات تطبيقات التوصيل؟", "يدعم صندوق التوصيل المزوّدين المفعّلين، ويتطلب ذلك تفعيل المزوّد وإعداد الفرع وربط منتجات نقطة البيع."),
        ("كيف تتم الموافقة على الاسترجاع والإلغاء؟", "يبحث الكاشير عن البيع ويطلب موافقة المدير، وتتطلب هذه العمليات اتصالًا بالإنترنت.")])}),
 ("bakery", "bakery-pos", "stock", "type", {
  "en": dict(nav="Bakeries and donut shops", title="Bakery & Donut Shop POS in Saudi Arabia | Ceevora POS",
   desc="POS for bakeries and donut shops in Saudi Arabia: central kitchen transfers, daily waste and leftovers, batch and expiry tracking, stock counts and VAT reports.",
   h1="POS for bakeries and donut shops",
   lead="Bake in a central kitchen, send trays to every shop and know what was sold, wasted or left over at close. Ceevora POS links the till to stock, transfers and accounting.",
   points=[("Central kitchen to every shop", "Receive finished goods from a central kitchen and transfer stock between shops."),
           ("Waste, damage and leftovers", "Record what was thrown away, damaged or left at the end of each day, per shop."),
           ("Batch and expiry tracking", "Track batches and expiry dates, run physical counts and review variances."),
           ("Orders for business customers", "Customer-specific prices, credit terms, standing orders and production lists by kitchen for dealers, schools and cafés."),
           ("Fast counter checkout", "Barcode scanning and menu buttons, discounts, returns and split payments in Arabic or English.")],
   faq=[("Can I track expiry dates and stock counts?", "Yes. Inventory includes batch and expiry tracking, physical counts and variance review."),
        ("Can I handle orders for business customers?", "The back-office workflow supports customer prices, credit terms, standing orders and production lists by kitchen.")]),
  "ar": dict(nav="المخابز ومحلات الدونات", title="نظام كاشير للمخابز ومحلات الدونات | سيڤورا POS",
   desc="نظام نقاط بيع للمخابز ومحلات الدونات في السعودية: تحويلات المطبخ المركزي، الهدر والمتبقي يوميًا، تتبع الدفعات وتواريخ الانتهاء، الجرد وتقارير الضريبة.",
   h1="نظام كاشير للمخابز ومحلات الدونات",
   lead="اخبز في مطبخ مركزي، وأرسل الصواني إلى كل فرع، واعرف ما بِيع وما هُدر وما تبقى عند الإغلاق. يربط سيڤورا POS الكاشير بالمخزون والتحويلات والمحاسبة.",
   points=[("من المطبخ المركزي إلى كل فرع", "استلم المنتجات الجاهزة من المطبخ المركزي وحوّل المخزون بين الفروع."),
           ("الهدر والتالف والمتبقي", "سجّل ما تم التخلص منه أو تلف أو تبقى في نهاية كل يوم لكل فرع."),
           ("تتبع الدفعات وتواريخ الانتهاء", "تتبع الدفعات وتواريخ الانتهاء، ونفّذ الجرد الفعلي وراجع الفروقات."),
           ("طلبات عملاء الأعمال", "أسعار خاصة بكل عميل، وشروط آجلة، وطلبات ثابتة، وقوائم إنتاج لكل مطبخ للموزعين والمدارس والمقاهي."),
           ("دفع سريع على الكاونتر", "قراءة الباركود وأزرار القائمة، الخصومات والمرتجعات وتقسيم الدفع بالعربية أو الإنجليزية.")],
   faq=[("هل يمكنني تتبع تواريخ الانتهاء والجرد؟", "نعم. يشمل المخزون تتبع الدفعات وتواريخ الانتهاء والجرد الفعلي ومراجعة الفروقات."),
        ("هل يمكنني إدارة طلبات عملاء الأعمال؟", "يدعم النظام أسعار العملاء والشروط الآجلة والطلبات الثابتة وقوائم الإنتاج لكل مطبخ.")])}),
 ("retail", "retail-pos", "products", "type", {
  "en": dict(nav="Specialty retail", title="Retail POS System for Saudi Shops | Ceevora POS",
   desc="Retail point of sale for specialty shops in Saudi Arabia: product photos, barcodes and units, stock counts and transfers, customer prices and VAT reports.",
   h1="Retail POS for specialty shops in Saudi Arabia",
   lead="Scan, sell and know exactly what is on the shelf in every shop. Ceevora POS keeps products, prices, stock and customer terms in one system.",
   points=[("Products, barcodes and units", "Product photos, categories, units of measure, barcodes and prices, with bilingual catalogue names."),
           ("Stock counts and transfers", "Count stock, review variances and adjustments, and move stock between shops."),
           ("Customer prices and credit", "Set customer-specific prices and credit terms for business buyers."),
           ("Promotions", "Build offers and combos and see how each promotion sold in the reports."),
           ("Role-based access", "Give staff access to their assigned shops only, with supervisor approval for actions such as stock adjustments.")],
   faq=[("Does Ceevora POS support Arabic?", "Yes. Ceevora POS supports Arabic and English interfaces, including right-to-left and bilingual catalogue names."),
        ("What hardware can we use?", "Windows or Android POS devices. Share your payment terminal, printer, cash drawer, scanner or scale models to confirm compatibility.")]),
  "ar": dict(nav="محلات التجزئة المتخصصة", title="نظام كاشير لمحلات التجزئة في السعودية | سيڤورا POS",
   desc="نظام نقاط بيع لمحلات التجزئة المتخصصة في السعودية: صور المنتجات والباركود والوحدات، الجرد والتحويلات، أسعار العملاء وتقارير ضريبة القيمة المضافة.",
   h1="نظام كاشير لمحلات التجزئة المتخصصة في السعودية",
   lead="امسح وبِع واعرف بدقة ما على الرف في كل فرع. يجمع سيڤورا POS المنتجات والأسعار والمخزون وشروط العملاء في نظام واحد.",
   points=[("المنتجات والباركود والوحدات", "صور المنتجات والفئات ووحدات القياس والباركود والأسعار، مع أسماء ثنائية اللغة."),
           ("الجرد والتحويلات", "اجرد المخزون، وراجع الفروقات والتسويات، وحوّل البضاعة بين الفروع."),
           ("أسعار العملاء والآجل", "حدد أسعارًا خاصة وشروطًا آجلة لعملاء الأعمال."),
           ("العروض", "أنشئ العروض والكومبو وتابع مبيعات كل عرض في التقارير."),
           ("صلاحيات حسب الدور", "امنح الموظفين الوصول إلى فروعهم فقط، مع موافقة المشرف على إجراءات مثل تسويات المخزون.")],
   faq=[("هل يدعم سيڤورا POS اللغة العربية؟", "نعم. يدعم واجهتين بالعربية والإنجليزية، بما في ذلك الاتجاه من اليمين إلى اليسار وأسماء المنتجات بلغتين."),
        ("ما الأجهزة التي يمكننا استخدامها؟", "أجهزة نقاط البيع بنظام ويندوز أو أندرويد. شارك طرازات جهاز الدفع والطابعة ودرج النقد والماسح والميزان لتأكيد التوافق.")])}),
 ("offline", "offline-pos", "terminal", "feature", {
  "en": dict(nav="Offline POS", title="Offline POS: Keep Selling When the Internet Drops | Ceevora POS",
   desc="Ceevora POS saves supported checkout sales on the till when the internet is down and syncs them to the cloud when it returns. Built for Saudi cafés, restaurants and shops.",
   h1="Keep selling when the internet drops",
   lead="An outage at lunchtime should not close your till. Ceevora POS records supported counter sales on the device and syncs them to the cloud when the connection comes back.",
   points=[("Record the sale on the POS device", "Supported checkout transactions are saved locally while the connection is down."),
           ("Sync when you are back online", "Saved sales go to the cloud database automatically once connectivity returns."),
           ("Know what needs a connection", "Online refunds, reports and provider integrations need connectivity. Electronic payments during an outage depend on your payment provider and terminal.")],
   faq=[("Does checkout work offline?", "A configured till can record core counter sales locally and sync them when the connection returns. Online refunds, reports and provider integrations require connectivity.")]),
  "ar": dict(nav="البيع دون اتصال", title="كاشير يعمل دون إنترنت: استمر في البيع | سيڤورا POS",
   desc="يحفظ سيڤورا POS مبيعات الكاشير المدعومة على الجهاز عند انقطاع الإنترنت ويزامنها مع السحابة عند عودته. مصمم للمقاهي والمطاعم والمحلات في السعودية.",
   h1="استمر في البيع عند انقطاع الإنترنت",
   lead="انقطاع الاتصال وقت الذروة لا يجب أن يوقف الكاشير. يسجل سيڤورا POS مبيعات الكاونتر المدعومة على الجهاز ويزامنها مع السحابة عند عودة الاتصال.",
   points=[("سجّل البيع على جهاز نقطة البيع", "تُحفظ عمليات الدفع المدعومة محليًا أثناء انقطاع الاتصال."),
           ("مزامنة عند عودة الاتصال", "تُرسل المبيعات المحفوظة إلى قاعدة البيانات السحابية تلقائيًا عند عودة الإنترنت."),
           ("اعرف ما يحتاج إلى اتصال", "يحتاج الاسترجاع عبر الإنترنت والتقارير وتكاملات المزوّدين إلى اتصال. ويعتمد الدفع الإلكتروني أثناء الانقطاع على مزوّد الدفع والجهاز.")],
   faq=[("هل يعمل الكاشير دون اتصال؟", "يمكن للجهاز المُعدّ تسجيل مبيعات الكاونتر الأساسية محليًا ومزامنتها عند عودة الاتصال. ويتطلب الاسترجاع عبر الإنترنت والتقارير وتكاملات المزوّدين اتصالًا.")])}),
 ("inventory", "inventory-management", "stock", "feature", {
  "en": dict(nav="Inventory management", title="Inventory Management for Cafés, Restaurants & Shops | Ceevora POS",
   desc="POS inventory for Saudi businesses: purchasing and receipts, recipe deduction, batch and expiry tracking, stock counts, variances and transfers between shops.",
   h1="Inventory that moves with every sale",
   lead="Purchasing, receipts, recipes, counts and transfers in the same system as your till, so stock levels follow what you actually sell.",
   points=[("Purchasing and receipts", "Raise purchases and receive deliveries for raw materials, packaging and finished goods."),
           ("Recipe deduction at checkout", "When a product has a recipe, each sale deducts its ingredients in the configured units."),
           ("Batches, expiry and counts", "Track batches and expiry dates, run physical counts and review variances and adjustments."),
           ("Transfers and the central kitchen", "Move stock between shops, receive from a central kitchen and record waste and damage.")],
   faq=[("Can sales use up recipe ingredients?", "Yes. When Inventory is enabled and a product has a recipe, checkout can deduct its ingredient quantities using the configured units.")]),
  "ar": dict(nav="إدارة المخزون", title="إدارة المخزون للمقاهي والمطاعم والمحلات | سيڤورا POS",
   desc="مخزون مرتبط بالكاشير للأعمال في السعودية: المشتريات والاستلام، خصم الوصفات، تتبع الدفعات وتواريخ الانتهاء، الجرد والفروقات والتحويلات بين الفروع.",
   h1="مخزون يتحرك مع كل عملية بيع",
   lead="المشتريات والاستلام والوصفات والجرد والتحويلات في النظام نفسه الذي يعمل عليه الكاشير، فتتبع مستويات المخزون ما تبيعه فعلًا.",
   points=[("المشتريات والاستلام", "أنشئ المشتريات واستلم التوريدات للمواد الخام والتغليف والمنتجات الجاهزة."),
           ("خصم الوصفات عند البيع", "عندما يكون للمنتج وصفة، يخصم كل بيع مكوناته بالوحدات المحددة."),
           ("الدفعات والانتهاء والجرد", "تتبع الدفعات وتواريخ الانتهاء، ونفّذ الجرد الفعلي وراجع الفروقات والتسويات."),
           ("التحويلات والمطبخ المركزي", "حوّل المخزون بين الفروع، واستلم من المطبخ المركزي، وسجّل الهدر والتالف.")],
   faq=[("هل يمكن للمبيعات خصم مكونات الوصفة؟", "نعم. عند تفعيل المخزون ووجود وصفة للمنتج، يخصم الكاشير كميات المكونات بالوحدات المحددة.")])}),
 ("branches", "multi-branch-pos", "stores", "feature", {
  "en": dict(nav="Multi-branch POS", title="Multi-Branch POS for Saudi Chains | Ceevora POS",
   desc="Run every branch from one console: shop-specific menus, terminals and staff roles, sales by branch and cashier, stock per location and daily journal vouchers per store.",
   h1="One console for every branch",
   lead="Add shops and tills as you grow. Each branch keeps its own menu, stock and staff access, and head office sees all of it in one place.",
   points=[("Branches and terminals", "Manage locations, register terminals and assign role-based access by location."),
           ("Menus and prices by shop", "Configure menus by shop and compare sales across locations."),
           ("Sales by branch, hour and cashier", "Filter reports by branch and store, terminal, cashier, product and category."),
           ("Accounting per store", "Store-level daily journal vouchers mapped to your chart of accounts.")],
   faq=[("Can I manage more than one shop?", "Yes. Organise tills under stores and branches, scope staff access by location, and use branch and store filters in sales reporting.")]),
  "ar": dict(nav="إدارة الفروع", title="نظام كاشير متعدد الفروع للسلاسل في السعودية | سيڤورا POS",
   desc="أدر كل الفروع من لوحة واحدة: قوائم وأجهزة وصلاحيات لكل فرع، المبيعات حسب الفرع والكاشير، المخزون لكل موقع وقيود يومية لكل فرع.",
   h1="لوحة واحدة لكل الفروع",
   lead="أضف الفروع والأجهزة مع نموك. يحتفظ كل فرع بقائمته ومخزونه وصلاحيات موظفيه، وترى الإدارة كل ذلك في مكان واحد.",
   points=[("الفروع والأجهزة", "أدر المواقع، وسجّل الأجهزة، وامنح الصلاحيات حسب الدور والموقع."),
           ("قوائم وأسعار لكل فرع", "اضبط القوائم لكل فرع وقارن المبيعات بين المواقع."),
           ("المبيعات حسب الفرع والساعة والكاشير", "صفِّ التقارير حسب الفرع والمتجر والجهاز والكاشير والمنتج والفئة."),
           ("محاسبة لكل فرع", "قيود يومية لكل فرع مرتبطة بدليل الحسابات.")],
   faq=[("هل يمكنني إدارة أكثر من فرع؟", "نعم. نظّم الأجهزة تحت المتاجر والفروع، وحدد صلاحيات الموظفين حسب الموقع، واستخدم فلاتر الفروع في تقارير المبيعات.")])}),
 ("ai", "ai-report-builder", "dashboard", "feature", {
  "en": dict(nav="AI Report Builder", title="AI Report Builder: Ask Your Sales Data | Ceevora POS",
   desc="Ask plain-language questions about your sales with Ceevora's optional AI Report Builder. Filter by date and location and export results. For Saudi cafés, restaurants and shops.",
   h1="Ask your sales a question",
   lead="Type a question about sales in plain language and get the report, filtered by date and location, ready to export. The AI Report Builder is an optional reporting module.",
   points=[("Plain-language questions", "Ask about sales the way you would ask your manager, without building the report by hand."),
           ("Date and location filters", "Narrow any answer to a date range or a set of shops."),
           ("Export the result", "Export supported results to share with your team or accountant.")],
   faq=[("Is the AI Report Builder included?", "It is an optional reporting module. Ask about it when you book your demo.")]),
  "ar": dict(nav="منشئ التقارير بالذكاء الاصطناعي", title="منشئ التقارير بالذكاء الاصطناعي: اسأل بيانات مبيعاتك | سيڤورا POS",
   desc="اطرح أسئلة عن مبيعاتك بلغة بسيطة مع منشئ التقارير الاختياري في سيڤورا. صفِّ حسب التاريخ والموقع وصدّر النتائج. للمقاهي والمطاعم والمحلات في السعودية.",
   h1="اسأل مبيعاتك سؤالًا",
   lead="اكتب سؤالًا عن المبيعات بلغة بسيطة واحصل على التقرير مصفّى حسب التاريخ والموقع وجاهزًا للتصدير. منشئ التقارير بالذكاء الاصطناعي وحدة تقارير اختيارية.",
   points=[("أسئلة بلغة بسيطة", "اسأل عن المبيعات كما تسأل مديرك، دون بناء التقرير يدويًا."),
           ("فلاتر التاريخ والموقع", "حدد أي إجابة بفترة زمنية أو مجموعة فروع."),
           ("صدّر النتيجة", "صدّر النتائج المدعومة لمشاركتها مع فريقك أو محاسبك.")],
   faq=[("هل منشئ التقارير بالذكاء الاصطناعي مشمول؟", "هو وحدة تقارير اختيارية. اسأل عنه عند حجز العرض التوضيحي.")])}),
 ("kitchen", "central-kitchen-pos", "stock", "feature", {
  "en": dict(nav="Central kitchen", title="POS with Central Kitchen for Bakery & Café Chains | Ceevora POS",
   desc="Run a central kitchen and several shops in one POS: receive finished goods, transfer stock between branches, track batches, expiry, waste and damage. For Saudi Arabia.",
   h1="A POS for shops supplied by a central kitchen",
   lead="Ceevora POS is a point of sale for bakery, donut and café chains that make products in one kitchen and sell them in several shops. Each shop receives finished goods into its own stock, sells them at the till and records what was wasted.",
   points=[("Receive from the central kitchen", "Shops receive finished goods from the kitchen into their own stock."),
           ("Transfer between shops", "Move stock from a branch that has too much to one that is running out."),
           ("Track batches and expiry", "Follow batch and expiry dates for raw materials, packaging and finished goods."),
           ("Record waste and damage", "Log what was thrown away or damaged, so a stock count difference has an explanation."),
           ("Deduct recipe ingredients", "When Inventory is enabled and a product has a recipe, each sale deducts its ingredients."),
           ("Sell to dealers, schools and cafés", "Keep customer-specific prices and credit terms for the businesses you supply.")],
   faq=[("What is a central kitchen POS?", "It is a point of sale linked to the stock of a shared production kitchen. The kitchen makes the goods, each shop receives them into its own stock, and sales at the till reduce that stock."),
        ("Can I move stock from one branch to another?", "Yes. Ceevora records transfers between shops as well as receipts from the central kitchen."),
        ("Can I sell on credit to other businesses?", "Yes. You can set customer-specific prices and credit terms for dealers, schools and cafés.")]),
  "ar": dict(nav="المطبخ المركزي", title="نظام كاشير مع مطبخ مركزي للمخابز والمقاهي | سيڤورا POS",
   desc="أدر المطبخ المركزي وعدة فروع في نظام كاشير واحد: استلام المنتجات الجاهزة، والتحويل بين الفروع، وتتبع الدفعات وتواريخ الانتهاء والهدر والتالف في السعودية.",
   h1="نظام كاشير للفروع التي يزوّدها مطبخ مركزي",
   lead="سيڤورا POS نظام نقاط بيع لسلاسل المخابز والدونات والمقاهي التي تُنتج في مطبخ واحد وتبيع في عدة فروع. يستلم كل فرع المنتجات الجاهزة في مخزونه، ويبيعها عند الكاشير، ويسجّل الهدر.",
   points=[("الاستلام من المطبخ المركزي", "تستلم الفروع المنتجات الجاهزة من المطبخ في مخزونها الخاص."),
           ("التحويل بين الفروع", "انقل المخزون من فرع لديه فائض إلى فرع أوشك مخزونه على النفاد."),
           ("تتبّع الدفعات وتواريخ الانتهاء", "تابع الدفعات وتواريخ الانتهاء للمواد الخام والتغليف والمنتجات الجاهزة."),
           ("تسجيل الهدر والتالف", "سجّل ما أُتلف أو تضرر ليكون لفروقات الجرد تفسير واضح."),
           ("خصم مكونات الوصفة", "عند تفعيل المخزون ووجود وصفة للمنتج، يخصم كل بيع مكوناته."),
           ("البيع للموزعين والمدارس والمقاهي", "احتفظ بأسعار خاصة وشروط ائتمان للمنشآت التي تزوّدها.")],
   faq=[("ما نظام الكاشير المرتبط بالمطبخ المركزي؟", "هو نظام نقاط بيع مرتبط بمخزون مطبخ إنتاج مشترك. يُنتج المطبخ الأصناف، ويستلمها كل فرع في مخزونه، ثم تخفّض المبيعات هذا المخزون."),
        ("هل يمكن نقل المخزون من فرع إلى آخر؟", "نعم. يسجّل سيڤورا التحويلات بين الفروع والاستلام من المطبخ المركزي."),
        ("هل يمكن البيع الآجل لمنشآت أخرى؟", "نعم. يمكنك تحديد أسعار خاصة وشروط ائتمان للموزعين والمدارس والمقاهي.")])}),
 ("accounting", "pos-accounting", "jv_details", "feature", {
  "en": dict(nav="POS accounting", title="POS with Accounting: Daily Journal Vouchers | Ceevora POS",
   desc="Ceevora POS turns each store's sales day into a daily journal voucher mapped to your chart of accounts, with drill-down to the receipts. For Saudi cafés and shops.",
   h1="From the till to the ledger, every day",
   lead="Ceevora POS turns a store's sales day into a daily journal voucher. Payment methods and business events are mapped to your chart of accounts, and your accountant can open a total and see the receipts behind it.",
   points=[("One voucher per store, per day", "Each store has its own daily journal voucher, so branches stay separate in the books."),
           ("Mapped to your chart of accounts", "Link payment methods and business events to the accounts you already use."),
           ("Drill down to receipts", "Open a voucher and trace its totals back to the receipts."),
           ("VAT in the sales reports", "Sales reports include VAT and export to CSV or Excel."),
           ("Cash reconciled at shift close", "Record cash in and out of the drawer and reconcile it when the shift closes.")],
   faq=[("What is a daily journal voucher in a POS?", "It is an accounting entry that sums up one store's sales day: how customers paid, the VAT and the accounts each amount belongs to."),
        ("Can my accountant check where a total came from?", "Yes. Vouchers in Ceevora drill down to the receipts behind them."),
        ("Can I export sales and VAT reports?", "Yes. Daily sales, promotions and VAT reports export to CSV or Excel.")]),
  "ar": dict(nav="محاسبة نقاط البيع", title="نظام كاشير مع محاسبة وقيود يومية | سيڤورا POS",
   desc="يحوّل سيڤورا POS مبيعات كل فرع إلى قيد يومي مرتبط بدليل الحسابات، مع إمكانية الرجوع إلى الإيصالات. للمقاهي والمطاعم والمحلات في السعودية.",
   h1="من الكاشير إلى دفتر الأستاذ كل يوم",
   lead="يحوّل سيڤورا POS يوم مبيعات الفرع إلى قيد يومي. تُربط طرق الدفع وأحداث العمل بدليل الحسابات لديك، ويستطيع محاسبك فتح أي إجمالي ورؤية الإيصالات التي يتكوّن منها.",
   points=[("قيد لكل فرع كل يوم", "لكل فرع قيده اليومي، فتبقى حسابات الفروع منفصلة."),
           ("مرتبط بدليل حساباتك", "اربط طرق الدفع وأحداث العمل بالحسابات التي تستخدمها."),
           ("الرجوع إلى الإيصالات", "افتح القيد وتتبّع إجمالياته حتى الإيصالات."),
           ("الضريبة في تقارير المبيعات", "تشمل تقارير المبيعات ضريبة القيمة المضافة وتُصدَّر إلى CSV أو Excel."),
           ("مطابقة النقد عند إغلاق الوردية", "سجّل النقد الداخل والخارج من الدرج وطابقه عند إغلاق الوردية.")],
   faq=[("ما القيد اليومي في نظام الكاشير؟", "هو قيد محاسبي يلخّص يوم مبيعات فرع واحد: طرق الدفع والضريبة والحسابات التي يعود إليها كل مبلغ."),
        ("هل يستطيع محاسبي معرفة مصدر أي إجمالي؟", "نعم. يمكن الانتقال من القيود في سيڤورا إلى الإيصالات التي تتكوّن منها."),
        ("هل يمكن تصدير تقارير المبيعات والضريبة؟", "نعم. تُصدَّر تقارير المبيعات اليومية والعروض والضريبة إلى CSV أو Excel.")])}),
 ("erp", "erp", "jv_details", "feature", {
  "en": dict(nav="ERP", title="ERP with POS for Restaurants & Shops in Saudi Arabia | Ceevora",
   desc="Ceevora ERP for Saudi restaurants, bakeries and shops: accounting, payables, receivables, inventory, production, budgets, HR and payroll. With or without the POS.",
   h1="ERP for restaurants, bakeries and shops in Saudi Arabia",
   lead="Ceevora is an ERP and point of sale system for cafés, bakeries, restaurants and retail in Saudi Arabia. It brings accounting, purchasing, inventory, production, HR and payroll into one system. Use it with the Ceevora POS, or buy the ERP without it.",
   points=[("General ledger and financial statements", "Trial balance, profit and loss, and balance sheet, built on your chart of accounts."),
           ("Payables and receivables", "Supplier bills and payments on one side, customer invoices and collections on the other."),
           ("Bank reconciliation", "Match your bank statement to the ledger."),
           ("Fixed assets", "Keep a record of equipment, fittings and other assets."),
           ("Budgets", "Plan a budget and compare it with what was really spent and earned."),
           ("Purchasing and inventory", "Purchase orders, deliveries, batches, expiry dates, stock counts and transfers."),
           ("Production and central kitchen", "Turn raw materials into finished goods and send them to your shops."),
           ("HR and payroll", "Manage employees and payroll in the same system as your accounts."),
           ("Projects and cost centres", "See income and costs by project, branch or department."),
           ("ZATCA e-invoicing", "Ceevora supports ZATCA e-invoicing, including Phase 2 (integration with the Fatoora platform).")],
   faq=[("Is Ceevora an ERP or a POS?", "It is both. Ceevora has a point of sale for the shop and an ERP for accounting, purchasing, inventory, production, HR and payroll."),
        ("Can I buy the ERP without the POS?", "Yes. You can use Ceevora ERP on its own and add the POS later."),
        ("What does an ERP add to a POS?", "A POS records sales. An ERP also handles supplier bills, bank reconciliation, assets, budgets, payroll and financial statements, so the whole business is in one system."),
        ("How much does Ceevora ERP cost?", "The price depends on your branches, users and modules. Ceevora gives you a quote by email or in an online meeting."),
        ("Is the ERP available in Arabic?", "Yes. Ceevora works in Arabic, right to left, and in English.")]),
  "ar": dict(nav="نظام ERP", title="نظام ERP مع كاشير للمطاعم والمحلات في السعودية | سيڤورا",
   desc="نظام سيڤورا ERP للمطاعم والمخابز والمحلات في السعودية: المحاسبة والموردون والعملاء والمخزون والإنتاج والموازنات والموارد البشرية والرواتب، مع الكاشير أو بدونه.",
   h1="نظام ERP للمطاعم والمخابز والمحلات في السعودية",
   lead="سيڤورا نظام تخطيط موارد (ERP) ونقاط بيع للمقاهي والمخابز والمطاعم ومحلات التجزئة في السعودية. يجمع المحاسبة والمشتريات والمخزون والإنتاج والموارد البشرية والرواتب في نظام واحد. استخدمه مع كاشير سيڤورا أو اشترِ نظام ERP وحده.",
   points=[("دفتر الأستاذ والقوائم المالية", "ميزان المراجعة وقائمة الدخل والميزانية العمومية وفق دليل حساباتك."),
           ("الذمم الدائنة والمدينة", "فواتير الموردين ومدفوعاتهم، وفواتير العملاء وتحصيلها."),
           ("التسويات البنكية", "طابق كشف حسابك البنكي مع دفتر الأستاذ."),
           ("الأصول الثابتة", "احتفظ بسجل للمعدات والتجهيزات والأصول الأخرى."),
           ("الموازنات", "ضع موازنة وقارنها بالمصروفات والإيرادات الفعلية."),
           ("المشتريات والمخزون", "أوامر الشراء والاستلام والدفعات وتواريخ الانتهاء والجرد والتحويلات."),
           ("الإنتاج والمطبخ المركزي", "حوّل المواد الخام إلى منتجات جاهزة وأرسلها إلى فروعك."),
           ("الموارد البشرية والرواتب", "أدر الموظفين والرواتب في النظام نفسه الذي يضم حساباتك."),
           ("المشاريع ومراكز التكلفة", "اطّلع على الإيرادات والتكاليف حسب المشروع أو الفرع أو القسم."),
           ("الفوترة الإلكترونية", "يدعم سيڤورا الفوترة الإلكترونية لهيئة الزكاة والضريبة والجمارك، بما فيها المرحلة الثانية (الربط مع منصة فاتورة).")],
   faq=[("هل سيڤورا نظام ERP أم كاشير؟", "كلاهما. يضم سيڤورا نقاط بيع للمتجر ونظام ERP للمحاسبة والمشتريات والمخزون والإنتاج والموارد البشرية والرواتب."),
        ("هل يمكن شراء نظام ERP بدون الكاشير؟", "نعم. يمكنك استخدام سيڤورا ERP وحده وإضافة الكاشير لاحقًا."),
        ("ماذا يضيف نظام ERP إلى الكاشير؟", "يسجّل الكاشير المبيعات، أما نظام ERP فيدير أيضًا فواتير الموردين والتسويات البنكية والأصول والموازنات والرواتب والقوائم المالية، فتصبح أعمالك كلها في نظام واحد."),
        ("كم سعر سيڤورا ERP؟", "يعتمد السعر على عدد الفروع والمستخدمين والوحدات. يقدّم سيڤورا عرض سعر بالبريد الإلكتروني أو في اجتماع عبر الإنترنت."),
        ("هل نظام ERP متاح بالعربية؟", "نعم. يعمل سيڤورا بالعربية من اليمين إلى اليسار وبالإنجليزية.")])}),
 ("about", "about", "dashboard", "guide", {
  "en": dict(nav="About Ceevora", title="What Is Ceevora? POS and ERP Features, Devices and Limits",
   desc="Ceevora is a POS and ERP system for cafés, bakeries, restaurants and retail in Saudi Arabia, in Arabic and English. The POS runs on Windows and Android.",
   h1="What is Ceevora?",
   lead="Ceevora (Arabic: سيڤورا) is a point of sale and ERP system for cafés, bakeries, donut shops, restaurants and specialty retail in Saudi Arabia, Canada and the Middle East. The POS runs on Windows and Android devices, and the ERP can be bought with it or on its own. Both work in Arabic and English.",
   points=[("Who it suits", "Shops that want sales, stock and daily accounting in one system, including chains with several branches or a central kitchen."),
           ("What it covers", "POS: checkout, shifts, promotions and reports. ERP: accounting, payables, receivables, bank reconciliation, assets, budgets, purchasing, inventory, production, HR and payroll."),
           ("Languages", "The whole system works in Arabic, right to left, and in English."),
           ("Devices", "Windows and Android POS devices. Printers, drawers, scanners, scales and payment terminals are confirmed model by model."),
           ("What needs the internet", "Supported counter sales work offline and sync later. Online refunds, reports and provider integrations need a connection."),
           ("Price", "Each business gets its own quote, by email or in an online meeting, based on its shops, tills and modules.")],
   faq=[("Is Ceevora an ERP or a POS?", "It is both, and you can buy the ERP with or without the POS."),
        ("Is Ceevora available in Arabic?", "Yes. Ceevora POS works in Arabic, right to left, and in English."),
        ("Which businesses is Ceevora for?", "Cafés, bakeries, donut shops, restaurants and specialty retail shops in Saudi Arabia, Canada and the Middle East, from one shop to several branches."),
        ("How much does Ceevora POS cost?", "The price depends on your shops, tills and modules. Ceevora gives you a quote by email or in an online meeting."),
        ("Does Ceevora support ZATCA e-invoicing?", "Yes. Ceevora supports ZATCA e-invoicing, including Phase 2 (integration with the Fatoora platform)."),
        ("How do I contact Ceevora?", "Email info@ceevora.com or book a demo on ceevora.com.")]),
  "ar": dict(nav="عن سيڤورا", title="ما هو سيڤورا؟ مزايا الكاشير ونظام ERP والأجهزة",
   desc="سيڤورا نظام كاشير ونظام ERP للمقاهي والمخابز والمطاعم والمحلات في السعودية، بالعربية والإنجليزية. يعمل الكاشير على أجهزة ويندوز وأندرويد.",
   h1="ما هو سيڤورا؟",
   lead="سيڤورا (بالإنجليزية Ceevora) نظام نقاط بيع ونظام ERP للمقاهي والمخابز ومحلات الدونات والمطاعم والمتاجر المتخصصة في السعودية وكندا والشرق الأوسط. يعمل الكاشير على أجهزة ويندوز وأندرويد، ويمكن شراء نظام ERP معه أو وحده. وكلاهما بالعربية والإنجليزية.",
   points=[("لمن يناسب", "للمحلات التي تريد المبيعات والمخزون والمحاسبة اليومية في نظام واحد، ومنها السلاسل متعددة الفروع أو ذات المطبخ المركزي."),
           ("ماذا يشمل", "الكاشير: البيع والورديات والعروض والتقارير. نظام ERP: المحاسبة والذمم الدائنة والمدينة والتسويات البنكية والأصول والموازنات والمشتريات والمخزون والإنتاج والموارد البشرية والرواتب."),
           ("اللغات", "يعمل النظام كاملًا بالعربية من اليمين إلى اليسار وبالإنجليزية."),
           ("الأجهزة", "أجهزة نقاط بيع ويندوز وأندرويد. ويُؤكَّد توافق الطابعات والأدراج والماسحات والموازين وأجهزة الدفع حسب الطراز."),
           ("ما يحتاج إلى الإنترنت", "تعمل مبيعات الكاونتر المدعومة دون اتصال وتُزامَن لاحقًا. ويحتاج الاسترجاع عبر الإنترنت والتقارير وتكاملات المزوّدين إلى اتصال."),
           ("السعر", "تحصل كل منشأة على عرض سعر خاص بالبريد الإلكتروني أو في اجتماع عبر الإنترنت، حسب الفروع والأجهزة والوحدات.")],
   faq=[("هل سيڤورا نظام ERP أم كاشير؟", "كلاهما، ويمكنك شراء نظام ERP مع الكاشير أو بدونه."),
        ("هل يدعم سيڤورا اللغة العربية؟", "نعم. يعمل سيڤورا POS بالعربية من اليمين إلى اليسار وبالإنجليزية."),
        ("لأي الأعمال صُمم سيڤورا؟", "للمقاهي والمخابز ومحلات الدونات والمطاعم والمتاجر المتخصصة في السعودية وكندا والشرق الأوسط، من فرع واحد إلى عدة فروع."),
        ("كم سعر سيڤورا POS؟", "يعتمد السعر على عدد الفروع والأجهزة والوحدات. يقدّم سيڤورا عرض سعر بالبريد الإلكتروني أو في اجتماع عبر الإنترنت."),
        ("هل يدعم سيڤورا الفوترة الإلكترونية للهيئة؟", "نعم. يدعم سيڤورا الفوترة الإلكترونية لهيئة الزكاة والضريبة والجمارك، بما فيها المرحلة الثانية (الربط مع منصة فاتورة)."),
        ("كيف أتواصل مع سيڤورا؟", "راسل info@ceevora.com أو احجز عرضًا من موقع ceevora.com.")])}),
 ("wave25", "zatca-wave-25", "terminal", "guide", {
  "en": dict(nav="ZATCA Wave 25", title="ZATCA Wave 25: 1 February 2027 Deadline for Shops | Ceevora",
   desc="ZATCA Wave 25 covers businesses with VAT-taxable revenue above SAR 187,500 in 2022 to 2025. Integrate by 1 February 2027. A plain checklist for cafés and shops.",
   h1="ZATCA Wave 25: what small shops must do by 1 February 2027",
   lead="ZATCA's twenty-fifth wave covers businesses whose revenue subject to VAT exceeded SAR 187,500 in 2022, 2023, 2024 or 2025. They must connect their e-invoicing system to the Fatoora platform by 1 February 2027. That brings in many small cafés, bakeries, restaurants and shops. This is general information, not tax advice.",
   points=[("1. Check your revenue", "Look at your revenue subject to VAT for 2022, 2023, 2024 and 2025. If it went above SAR 187,500, check with ZATCA or your accountant whether you are in this wave."),
           ("2. Look for ZATCA's notice", "ZATCA notifies the businesses in each wave. Check the email and mobile number on your ZATCA account are up to date."),
           ("3. Ask your POS provider one question", "Does this system support Phase 2 integration today, for my business? Ask for the answer in writing. A receipt with a QR code is Phase 1 and is not enough."),
           ("4. Count your tills", "List every branch and every device that issues invoices, because each one may need to be connected."),
           ("5. Get your Fatoora login ready", "The person with access to your Fatoora account creates the one-time code used to connect a system."),
           ("6. Test before the deadline", "Connect, make a sale and a refund, and confirm ZATCA accepted both. Leave time to fix problems.")],
   faq=[("Who is in ZATCA Wave 25?", "Businesses whose revenue subject to VAT exceeded SAR 187,500 in 2022, 2023, 2024 or 2025, according to ZATCA's announcement of 24 July 2026."),
        ("What is the ZATCA Wave 25 deadline?", "1 February 2027."),
        ("Is a QR code on the receipt enough?", "No. A QR code is part of Phase 1. Phase 2 means your system connects to ZATCA's Fatoora platform."),
        ("Does Ceevora support Phase 2?", "Yes. Ceevora supports ZATCA e-invoicing, including Phase 2. Contact us with your number of branches and tills, and we will tell you how long your setup would take.")],
   src=("Source: ZATCA, twenty-fifth wave announcement", "https://zatca.gov.sa/en/MediaCenter/News/Pages/Wave25-E-invoicing.aspx")),
  "ar": dict(nav="الموجة 25 للفوترة", title="الموجة 25 للفوترة الإلكترونية: المهلة 1 فبراير 2027 | سيڤورا",
   desc="تشمل الموجة 25 من الفوترة الإلكترونية المنشآت التي تجاوزت إيراداتها الخاضعة للضريبة 187,500 ريال في 2022 إلى 2025. الربط قبل 1 فبراير 2027. قائمة عملية للمحلات.",
   h1="الموجة 25: ما المطلوب من المحلات الصغيرة قبل 1 فبراير 2027",
   lead="تشمل الموجة الخامسة والعشرون المنشآت التي تجاوزت إيراداتها الخاضعة لضريبة القيمة المضافة 187,500 ريال في 2022 أو 2023 أو 2024 أو 2025. وعليها ربط نظام الفوترة بمنصة فاتورة في موعد أقصاه 1 فبراير 2027. ويشمل ذلك كثيرًا من المقاهي والمخابز والمطاعم والمحلات الصغيرة. هذه معلومات عامة وليست استشارة ضريبية.",
   points=[("1. راجع إيراداتك", "راجع إيراداتك الخاضعة للضريبة في 2022 و2023 و2024 و2025. إذا تجاوزت 187,500 ريال فتأكد من الهيئة أو محاسبك هل تشملك هذه الموجة."),
           ("2. ابحث عن إشعار الهيئة", "تُشعر الهيئة المنشآت المشمولة في كل موجة. تأكد من تحديث البريد الإلكتروني ورقم الجوال في حسابك لدى الهيئة."),
           ("3. اسأل مزوّد الكاشير سؤالًا واحدًا", "هل يدعم هذا النظام الربط في المرحلة الثانية اليوم لمنشأتي؟ اطلب الإجابة كتابيًا. فالإيصال الذي يحمل رمز QR يخص المرحلة الأولى ولا يكفي."),
           ("4. احصر أجهزتك", "اكتب كل فرع وكل جهاز يصدر الفواتير، فقد يحتاج كل منها إلى الربط."),
           ("5. جهّز الدخول إلى منصة فاتورة", "الشخص المخوّل في حساب فاتورة هو من ينشئ رمز التحقق المستخدم لربط النظام."),
           ("6. اختبر قبل الموعد", "اربط النظام ونفّذ عملية بيع وعملية استرجاع، وتأكد من قبول الهيئة لهما. واترك وقتًا لمعالجة أي مشكلة.")],
   faq=[("من تشملهم الموجة 25؟", "المنشآت التي تجاوزت إيراداتها الخاضعة لضريبة القيمة المضافة 187,500 ريال في 2022 أو 2023 أو 2024 أو 2025، وفق إعلان الهيئة في 24 يوليو 2026."),
        ("ما الموعد النهائي للموجة 25؟", "1 فبراير 2027."),
        ("هل يكفي رمز QR على الإيصال؟", "لا. رمز QR من متطلبات المرحلة الأولى. أما المرحلة الثانية فتعني ربط نظامك بمنصة فاتورة."),
        ("هل يدعم سيڤورا المرحلة الثانية؟", "نعم. يدعم سيڤورا الفوترة الإلكترونية للهيئة بما فيها المرحلة الثانية. أرسل لنا عدد فروعك وأجهزتك لنخبرك بالمدة التي يحتاجها إعدادك.")],
   src=("المصدر: إعلان هيئة الزكاة والضريبة والجمارك عن الموجة الخامسة والعشرين", "https://zatca.gov.sa/en/MediaCenter/News/Pages/Wave25-E-invoicing.aspx"))}),
 ("zatca", "zatca-e-invoicing", "jv_details", "guide", {
  "en": dict(nav="ZATCA e-invoicing guide", title="ZATCA E-Invoicing (Fatoora) Guide for Saudi Shops | Ceevora POS",
   desc="A plain guide to ZATCA e-invoicing in Saudi Arabia: Phase 1 generation, Phase 2 integration waves, what changes at the till and what to ask your POS provider.",
   h1="ZATCA e-invoicing: a plain guide for cafés, restaurants and shops",
   lead="Saudi Arabia's e-invoicing rules (known as Fatoora) apply to VAT-registered businesses. This guide explains the two phases and the questions to ask before you choose or change a POS. It is general information, not tax advice: always check the official rules on zatca.gov.sa.",
   points=[("Phase 1: Generation (from 4 December 2021)", "VAT-registered businesses must issue and keep invoices electronically through a compliant solution. Handwritten and simple text-editor invoices are no longer accepted. Simplified tax invoices, the receipts you give walk-in customers, carry a QR code."),
           ("Phase 2: Integration (from 1 January 2023, in waves)", "The invoicing solution connects to ZATCA's Fatoora platform. ZATCA brings businesses in by waves based on revenue and notifies each one ahead of its date. Standard (business-to-business) invoices are cleared by ZATCA before they are shared; simplified invoices are reported shortly after the sale."),
           ("What changes at the till", "Every receipt must come from the compliant system, with the right VAT and QR code. Paper workarounds during an outage need a plan, so ask how offline sales are handled."),
           ("What to ask your POS provider", "Which phase and wave the provider supports for your business, how onboarding with ZATCA works, how offline sales are reported later, and how VAT reports reconcile to your accounts."),
           ("Where Ceevora fits", "Ceevora supports ZATCA e-invoicing, including Phase 2 (integration with the Fatoora platform). Sales reports include VAT, and receipts trace back to daily journal vouchers. Tell us your wave date and we will plan the setup with you.")],
   faq=[("Who has to follow ZATCA e-invoicing?", "VAT-registered persons in Saudi Arabia. Check zatca.gov.sa for the rules and exemptions that apply to you."),
        ("How do I know when Phase 2 applies to my business?", "ZATCA notifies businesses in advance of their integration wave. Check zatca.gov.sa and your ZATCA account for your date.")]),
  "ar": dict(nav="دليل الفوترة الإلكترونية (فاتورة)", title="دليل الفوترة الإلكترونية من الزكاة والضريبة (فاتورة) | سيڤورا POS",
   desc="دليل مبسط للفوترة الإلكترونية في السعودية: المرحلة الأولى (الإصدار)، موجات المرحلة الثانية (الربط والتكامل)، ما يتغير عند الكاشير وما تسأل عنه مزوّد نقاط البيع.",
   h1="الفوترة الإلكترونية (فاتورة): دليل مبسط للمقاهي والمطاعم والمحلات",
   lead="تنطبق قواعد الفوترة الإلكترونية في السعودية (فاتورة) على المسجلين في ضريبة القيمة المضافة. يشرح هذا الدليل المرحلتين والأسئلة التي تطرحها قبل اختيار نظام نقاط بيع أو تغييره. هذه معلومات عامة وليست استشارة ضريبية، فراجع دائمًا القواعد الرسمية على zatca.gov.sa.",
   points=[("المرحلة الأولى: الإصدار (من 4 ديسمبر 2021)", "يجب على المسجلين في ضريبة القيمة المضافة إصدار الفواتير وحفظها إلكترونيًا عبر حل متوافق، ولم تعد الفواتير المكتوبة يدويًا أو بمحرر نصوص بسيط مقبولة. وتحمل الفاتورة الضريبية المبسطة، أي إيصال العميل في المتجر، رمز الاستجابة السريعة (QR)."),
           ("المرحلة الثانية: الربط والتكامل (من 1 يناير 2023 على موجات)", "يرتبط حل الفوترة بمنصة فاتورة التابعة للهيئة. وتُدخل الهيئة المنشآت على موجات بحسب الإيرادات، وتُبلغ كل منشأة قبل موعدها. وتُعتمد الفواتير الضريبية القياسية (بين المنشآت) من الهيئة قبل مشاركتها، بينما يُبلَّغ عن الفواتير المبسطة بعد البيع بوقت قصير."),
           ("ما يتغير عند الكاشير", "يجب أن يصدر كل إيصال من النظام المتوافق بضريبة صحيحة ورمز QR. وتحتاج الحلول الورقية وقت الانقطاع إلى خطة، فاسأل كيف تُعالج المبيعات دون اتصال."),
           ("ما تسأل عنه مزوّد نقاط البيع", "أي مرحلة وموجة يدعمها المزوّد لمنشأتك، وكيف يتم التسجيل مع الهيئة، وكيف يُبلَّغ عن المبيعات دون اتصال لاحقًا، وكيف تتطابق تقارير الضريبة مع حساباتك."),
           ("أين يأتي دور سيڤورا", "يدعم سيڤورا الفوترة الإلكترونية لهيئة الزكاة والضريبة والجمارك، بما فيها المرحلة الثانية (الربط مع منصة فاتورة). تتضمن تقارير المبيعات ضريبة القيمة المضافة، وتصل الإيصالات إلى القيود اليومية. أخبرنا بموعد موجتك لنخطط الإعداد معك.")],
   faq=[("من يجب عليه الالتزام بالفوترة الإلكترونية؟", "المسجلون في ضريبة القيمة المضافة في السعودية. راجع zatca.gov.sa للقواعد والاستثناءات التي تنطبق عليك."),
        ("كيف أعرف متى تنطبق المرحلة الثانية على منشأتي؟", "تُبلغ الهيئة المنشآت مسبقًا بموجة الربط الخاصة بها. راجع zatca.gov.sa وحسابك لدى الهيئة لمعرفة موعدك.")])}),
 ("choose", "how-to-choose-a-pos", "terminal", "guide", {
  "en": dict(nav="How to choose a POS", title="How to Choose a POS System in Saudi Arabia | Ceevora POS",
   desc="A buyer's checklist for choosing a POS or cashier system in Saudi Arabia: ZATCA, mada, offline sales, Arabic receipts, stock, support, true cost and demo tests.",
   h1="How to choose a POS system in Saudi Arabia",
   lead="A POS (point of sale, or cashier system) records each sale, takes the payment, prints the receipt and updates stock and reports. To choose one, check ZATCA support, mada payments, offline sales and Arabic first. Then test your busiest hour in a live demo before you compare prices.",
   points=[("1. Ask about ZATCA in writing", "VAT-registered businesses must follow the e-invoicing rules. Ask which phase and wave the provider supports for your business, and how sales made offline are reported later."),
           ("2. Check mada and your payment terminal", "Ask which terminals and payment providers are supported, whether the amount goes to the terminal by itself, and how a failed payment is handled."),
           ("3. Turn the internet off in the demo", "Make a sale, print the receipt and reconnect. Ask which jobs still need a connection. Refunds and reports often do."),
           ("4. Use it in Arabic", "Look at the cashier screen, receipt and reports in Arabic, not only the menu names. Let a cashier try it, not only the owner."),
           ("5. Follow one item through stock", "Sell a latte and see whether milk, beans and the cup are deducted. Then try waste, a stock count and a transfer between branches."),
           ("6. Close a shift", "Count the drawer, record cash in and out, and see how a shortage is shown and who approved each refund."),
           ("7. Follow the money to your accounts", "Ask your accountant to check how a day's sales, VAT and payment methods reach the ledger, and whether a total can be traced to its receipts."),
           ("8. Add up the full cost", "Ask for the price per branch, till and user, then add hardware, setup, training, payment fees and extra modules. Compare the total for two years."),
           ("9. Ask how you would leave", "Check the contract length, the notice period and whether you can export your products, customers and sales.")],
   faq=[("What is the best POS system in Saudi Arabia?", "There is no single best one: it depends on your shop. The right system supports ZATCA for your wave, works with your payment terminal, keeps selling offline, runs fully in Arabic and passes a test of your busiest hour. Ceevora is built for cafés, bakeries, restaurants and shops that want sales, stock and accounts together."),
        ("What is the difference between a POS and a cashier system?", "In daily use they mean the same thing. A modern POS also covers stock, staff permissions, reports and accounting, not only the cash drawer."),
        ("Does a small café need a POS?", "If the café is VAT-registered, it must issue electronic invoices from a compliant system. Even below that, a POS shows which items sell and whether the drawer balances."),
        ("Can a POS work without the internet?", "Many can record sales offline and sync later, but the limits differ. In Ceevora, supported counter sales are saved on the till and sync when the connection returns. Refunds and reports need a connection.")]),
  "ar": dict(nav="كيف تختار نظام كاشير", title="كيف تختار نظام كاشير في السعودية؟ دليل الشراء | سيڤورا POS",
   desc="قائمة عملية لاختيار نظام كاشير أو نقاط بيع في السعودية: الفوترة الإلكترونية، مدى، البيع دون اتصال، الإيصال العربي، المخزون، الدعم، التكلفة الكاملة واختبارات العرض.",
   h1="كيف تختار نظام كاشير في السعودية؟",
   lead="نظام الكاشير (نقطة البيع أو POS) يسجّل كل عملية بيع، ويستقبل الدفع، ويطبع الإيصال، ويحدّث المخزون والتقارير. لاختياره، تحقّق أولًا من الفوترة الإلكترونية ومدى والبيع دون اتصال واللغة العربية، ثم جرّب ساعة الذروة في عرض حي قبل مقارنة الأسعار.",
   points=[("1. اسأل عن الفوترة الإلكترونية كتابيًا", "يجب على المسجلين في ضريبة القيمة المضافة الالتزام بقواعد الفوترة الإلكترونية. اسأل عن المرحلة والموجة التي يدعمها المزوّد لمنشأتك، وكيف يُبلَّغ لاحقًا عن المبيعات دون اتصال."),
           ("2. تحقّق من مدى وجهاز الدفع", "اسأل عن الأجهزة ومزوّدي الدفع المدعومين، وهل ينتقل المبلغ إلى الجهاز تلقائيًا، وكيف تُعالج العملية الفاشلة."),
           ("3. اقطع الإنترنت أثناء العرض", "أجرِ عملية بيع واطبع الإيصال ثم أعد الاتصال. اسأل عمّا يحتاج إلى اتصال، فغالبًا ما يحتاج إليه الاسترجاع والتقارير."),
           ("4. استخدمه بالعربية", "راجع شاشة الكاشير والإيصال والتقارير بالعربية، لا أسماء القائمة فقط. ودع الكاشير يجرّبه، لا المالك وحده."),
           ("5. تتبّع صنفًا واحدًا في المخزون", "بِع لاتيه وانظر هل يُخصم الحليب والبن والكوب. ثم جرّب الهدر والجرد والتحويل بين الفروع."),
           ("6. أغلق وردية", "عُدّ النقد في الدرج، وسجّل الداخل والخارج، وانظر كيف يظهر العجز ومن وافق على كل استرجاع."),
           ("7. تتبّع المال حتى حساباتك", "اطلب من محاسبك مراجعة وصول مبيعات اليوم والضريبة وطرق الدفع إلى الدفتر، وهل يمكن تتبع الإجمالي حتى إيصالاته."),
           ("8. احسب التكلفة الكاملة", "اطلب السعر لكل فرع وجهاز ومستخدم، ثم أضف الأجهزة والإعداد والتدريب ورسوم الدفع والوحدات الإضافية. قارن الإجمالي لسنتين."),
           ("9. اسأل كيف تنتقل إلى نظام آخر", "راجع مدة العقد ومهلة الإشعار وهل يمكنك تصدير المنتجات والعملاء والمبيعات.")],
   faq=[("ما أفضل نظام نقاط بيع في السعودية؟", "لا يوجد نظام واحد هو الأفضل للجميع، فالأمر يعتمد على متجرك. أفضل نظام نقاط بيع لك هو الذي يدعم الفوترة الإلكترونية لموجتك، ويعمل مع جهاز الدفع لديك، ويستمر في البيع دون اتصال، ويعمل كاملًا بالعربية، وينجح في اختبار ساعة الذروة. وسيڤورا مصمم للمقاهي والمخابز والمطاعم والمحلات التي تريد المبيعات والمخزون والحسابات معًا."),
        ("ما الفرق بين نقطة البيع ونظام الكاشير؟", "في الاستخدام اليومي هما الشيء نفسه. ويشمل نظام نقاط البيع الحديث المخزون وصلاحيات الموظفين والتقارير والمحاسبة، لا درج النقد فقط."),
        ("هل يحتاج المقهى الصغير إلى نظام كاشير؟", "إذا كان المقهى مسجلًا في ضريبة القيمة المضافة فعليه إصدار فواتير إلكترونية من نظام متوافق. وحتى دون ذلك، يوضح النظام الأصناف الأكثر مبيعًا وهل النقد في الدرج مطابق."),
        ("هل يعمل نظام الكاشير دون إنترنت؟", "يستطيع كثير منها تسجيل المبيعات دون اتصال ومزامنتها لاحقًا، لكن الحدود تختلف. في سيڤورا تُحفظ مبيعات الكاونتر المدعومة على الجهاز وتُزامَن عند عودة الاتصال، ويحتاج الاسترجاع والتقارير إلى اتصال.")])}),
("saudi", "saudi-arabia", "terminal", "type", {
  "en": dict(nav="Saudi Arabia", title="POS System in Saudi Arabia: Arabic, VAT and ZATCA | Ceevora",
    desc="A POS and ERP system for shops in Saudi Arabia: Arabic and English screens, mada payments, ZATCA e-invoicing including Phase 2, offline sales and branch stock.",
    h1="POS system for shops in Saudi Arabia",
    lead="Ceevora is a POS and ERP system for cafés, bakeries, restaurants and specialty shops across Saudi Arabia. Cashiers work in Arabic or English, sales keep going when the internet drops, and each branch sends its daily totals to your accounts.",
    points=[
      ("ZATCA e-invoicing", "Ceevora supports ZATCA e-invoicing, including Phase 2, which connects to the Fatoora platform. We check your wave and setup with you before you start."),
      ("Arabic from till to report", "Screens run right to left in Arabic and left to right in English."),
      ("mada, cards and cash", "Take cash, mada, Visa, Mastercard and digital wallets, or split one bill. Payment terminals are confirmed model by model."),
      ("Branches in different cities", "Give Riyadh, Jeddah and Dammam their own menus, prices and staff access, and see them all in one console."),
      ("Central kitchen", "Send finished goods from the kitchen to each shop and record what arrives, what is wasted and what is damaged."),
      ("Daily journal vouchers", "Each store's sales, VAT and payment methods reach the ledger every day, and you can trace a total back to its receipts.")],
    faq=[
      ("Which Saudi cities can use Ceevora?", "Any city. Ceevora is cloud based, and demos are held online."),
      ("Does Ceevora support ZATCA Phase 2?", "Yes. Ceevora supports ZATCA e-invoicing, including Phase 2 (integration with the Fatoora platform)."),
      ("Can I buy the ERP without the POS?", "Yes. The ERP can be bought with the POS or on its own."),
      ("How much does it cost?", "The price depends on your shops, tills and modules. Ceevora gives you a quote by email or in an online meeting.")]),
  "ar": dict(nav="السعودية", title="نظام نقاط بيع في السعودية يدعم الفوترة الإلكترونية | سيڤورا",
    desc="نظام نقاط بيع وERP للمحلات في السعودية: شاشات بالعربية والإنجليزية، ومدى، والفوترة الإلكترونية بما فيها المرحلة الثانية، والبيع دون اتصال، ومخزون الفروع.",
    h1="نظام نقاط بيع للمحلات في السعودية",
    lead="سيڤورا نظام نقاط بيع ونظام ERP للمقاهي والمخابز والمطاعم والمتاجر المتخصصة في أنحاء السعودية. يعمل الكاشير بالعربية أو الإنجليزية، ويستمر البيع عند انقطاع الإنترنت، وتصل إجماليات كل فرع إلى حساباتك يوميًا.",
    points=[
      ("الفوترة الإلكترونية", "يدعم سيڤورا الفوترة الإلكترونية لهيئة الزكاة والضريبة والجمارك، بما فيها المرحلة الثانية التي ترتبط بمنصة فاتورة. ونراجع معك الموجة والإعداد قبل البدء."),
      ("العربية من الكاشير إلى التقرير", "تعمل الشاشات من اليمين إلى اليسار بالعربية، ومن اليسار إلى اليمين بالإنجليزية."),
      ("مدى والبطاقات والنقد", "استقبل النقد ومدى وفيزا وماستركارد والمحافظ الرقمية، أو قسّم الفاتورة الواحدة. ويُؤكَّد توافق أجهزة الدفع حسب الطراز."),
      ("فروع في مدن مختلفة", "خصّص لفروع الرياض وجدة والدمام قوائمها وأسعارها وصلاحيات موظفيها، وتابعها كلها من لوحة واحدة."),
      ("المطبخ المركزي", "أرسل المنتجات الجاهزة من المطبخ إلى كل فرع، وسجّل ما وصل وما هُدر وما تلف."),
      ("قيود يومية", "تصل مبيعات كل فرع والضريبة وطرق الدفع إلى الدفتر يوميًا، ويمكنك تتبع أي إجمالي حتى إيصالاته.")],
    faq=[
      ("في أي مدن سعودية يمكن استخدام سيڤورا؟", "في أي مدينة. سيڤورا نظام سحابي، وتُقدَّم العروض عبر الإنترنت."),
      ("هل يدعم سيڤورا المرحلة الثانية من الفوترة الإلكترونية؟", "نعم. يدعم سيڤورا الفوترة الإلكترونية لهيئة الزكاة والضريبة والجمارك، بما فيها المرحلة الثانية (الربط مع منصة فاتورة)."),
      ("هل يمكن شراء نظام ERP دون الكاشير؟", "نعم. يمكن شراء نظام ERP مع الكاشير أو وحده."),
      ("كم السعر؟", "يعتمد السعر على عدد الفروع والأجهزة والوحدات. يقدّم سيڤورا عرض سعر بالبريد الإلكتروني أو في اجتماع عبر الإنترنت.")])}),
("canada", "canada", "stock", "type", {
  "en": dict(nav="Canada", title="POS System in Canada for Cafés, Bakeries & Shops | Ceevora",
    desc="Ceevora is a POS and ERP system for cafés, bakeries, restaurants and shops in Canada: offline sales, recipes and stock, branch transfers and daily accounting.",
    h1="POS system for cafés, bakeries and shops in Canada",
    lead="Ceevora is a POS and ERP system for cafés, bakeries, restaurants and specialty shops in Canada. It handles checkout, stock, shifts and daily accounting in one place, in English and Arabic, on Windows and Android devices.",
    points=[
      ("Keep selling offline", "Supported counter sales are saved on the till when the internet drops and sync when it returns. Refunds and reports need a connection."),
      ("Recipes and ingredients", "Sell a latte or a box of donuts and the ingredients come off stock when inventory is switched on."),
      ("Several shops, one console", "Set menus, prices and staff access for each location, and compare sales by shop, hour, cashier and product."),
      ("Central kitchen and transfers", "Move finished goods from your kitchen to each shop, and record waste and damage."),
      ("Daily accounting", "Sales, tax and payment methods are mapped to your chart of accounts, with a daily journal voucher for each store."),
      ("Sales tax for your province", "Rates differ: Ontario charges 13% HST, while Alberta charges 5% GST. We go through the setup for your province in the demo, before you buy.")],
    faq=[
      ("Does Ceevora sell in Canada?", "Yes. Ceevora sells to businesses in Canada as well as Saudi Arabia. Choose Canada in the demo form and we will reply by email."),
      ("Which payment terminals work in Canada?", "Terminals are confirmed model by model. Tell us which terminal and payment provider you use, and we will check before you commit."),
      ("Can I use Ceevora in a Quebec restaurant?", "Ask us first. Quebec requires most restaurants and bars to use a sales recording system certified by Revenu Québec, so this must be confirmed before you plan an opening there."),
      ("Can my staff use it in Arabic?", "Yes. Ceevora works in English and in Arabic, right to left."),
      ("How much does it cost?", "The price depends on your shops, tills and modules. Ceevora gives you a quote by email or in an online meeting.")]),
  "ar": dict(nav="كندا", title="نظام كاشير في كندا للمقاهي والمخابز والمحلات | سيڤورا",
    desc="سيڤورا نظام كاشير ونظام ERP للمقاهي والمخابز والمطاعم والمحلات في كندا: البيع دون اتصال، والوصفات والمخزون، والتحويل بين الفروع، والمحاسبة اليومية.",
    h1="نظام كاشير للمقاهي والمخابز والمحلات في كندا",
    lead="سيڤورا نظام كاشير ونظام ERP للمقاهي والمخابز والمطاعم والمتاجر المتخصصة في كندا. يجمع البيع والمخزون والورديات والمحاسبة اليومية في مكان واحد، بالعربية والإنجليزية، على أجهزة ويندوز وأندرويد.",
    points=[
      ("استمر في البيع دون إنترنت", "تُحفظ مبيعات الكاونتر المدعومة على الجهاز عند انقطاع الإنترنت وتُزامَن عند عودته. ويحتاج الاسترجاع والتقارير إلى اتصال."),
      ("الوصفات والمكونات", "بِع لاتيه أو علبة دونات فتُخصم المكونات من المخزون عند تفعيل إدارة المخزون."),
      ("عدة فروع في لوحة واحدة", "حدّد القوائم والأسعار وصلاحيات الموظفين لكل موقع، وقارن المبيعات حسب الفرع والساعة والكاشير والمنتج."),
      ("المطبخ المركزي والتحويلات", "انقل المنتجات الجاهزة من المطبخ إلى كل فرع، وسجّل الهدر والتالف."),
      ("محاسبة يومية", "تُربط المبيعات والضريبة وطرق الدفع بدليل حساباتك، مع قيد يومي لكل فرع."),
      ("ضريبة المبيعات في مقاطعتك", "تختلف النسب: تفرض أونتاريو ضريبة HST بنسبة 13%، بينما تفرض ألبرتا ضريبة GST بنسبة 5%. نراجع معك إعداد مقاطعتك أثناء العرض وقبل الشراء.")],
    faq=[
      ("هل يُباع سيڤورا في كندا؟", "نعم. يبيع سيڤورا للمنشآت في كندا كما في السعودية. اختر كندا في نموذج طلب العرض وسنرد عليك بالبريد الإلكتروني."),
      ("ما أجهزة الدفع التي تعمل في كندا؟", "يُؤكَّد توافق الأجهزة حسب الطراز. أخبرنا بجهازك ومزوّد الدفع، وسنتحقق قبل أن تلتزم."),
      ("هل يمكن استخدام سيڤورا في مطعم في كيبيك؟", "اسألنا أولًا. تشترط كيبيك على معظم المطاعم والحانات استخدام نظام تسجيل مبيعات معتمد من Revenu Québec، لذلك يجب تأكيد الأمر قبل التخطيط للافتتاح هناك."),
      ("هل يستطيع الموظفون استخدامه بالعربية؟", "نعم. يعمل سيڤورا بالعربية من اليمين إلى اليسار وبالإنجليزية."),
      ("كم السعر؟", "يعتمد السعر على عدد الفروع والأجهزة والوحدات. يقدّم سيڤورا عرض سعر بالبريد الإلكتروني أو في اجتماع عبر الإنترنت.")])}),
]

# guide pages that are marked up as articles, with the date their facts were last checked
MODIFIED = {k: "2027-01-01" for k in ("erp", "kitchen", "accounting", "about", "saudi", "canada")}  # last real content change, for the sitemap
ARTICLE = {"wave25": "2027-01-01", "zatca": "2027-01-01", "choose": "2027-01-01"}

UI = {
 "en": dict(sol="Solutions", home="Home", demo="Book a demo", other="العربية", flag="sa", olang="ar", types="Who it's for", features="Features", guides="Guides",
            what="What you get", check="What to check", cta_t="See it on your kind of shop", cta_b="Tell us how many shops and registers you run. We will walk through a sale, shift close, stock transfer and daily journal voucher.",
            faq="Common questions", more="More from Ceevora POS", tag="POS and ERP for Saudi Arabia and Canada", rights="All rights reserved.", contact="Contact", shot="Ceevora POS screen", tour="Watch the tour"),
 "ar": dict(sol="الحلول", home="الرئيسية", demo="احجز عرضًا", other="English", flag="ca", olang="en", types="لمن هذا النظام", features="المزايا", guides="أدلة",
            what="ما الذي تحصل عليه", check="ما الذي تتحقق منه", cta_t="شاهده على نوع متجرك", cta_b="أخبرنا بعدد الفروع والأجهزة لديك، وسنعرض لك عملية بيع وإغلاق وردية وتحويل مخزون وقيدًا يوميًا.",
            faq="أسئلة شائعة", more="المزيد من سيڤورا POS", tag="نقاط البيع ونظام ERP في السعودية وكندا", rights="جميع الحقوق محفوظة.", contact="تواصل معنا", shot="شاشة من سيڤورا POS", tour="شاهد الجولة"),
}


def url(lang, slug=""):
    return SITE + ("ar/" if lang == "ar" else "") + (slug + "/" if slug else "")


def shot(lang, k, R, alt):
    w, h = Image.open(f"assets/{'ar/' if lang == 'ar' else ''}cevora-{k}{'-1600' if lang == 'ar' else ''}.webp").size
    if lang == "ar":
        srcset = ", ".join(f"{R}assets/ar/cevora-{k}-{w}.webp {w}w" for w in AR_W)
        return f'<img src="{R}assets/ar/cevora-{k}-1600.webp" srcset="{srcset}" sizes="(max-width: 1212px) 100vw, 1180px" alt="{E(alt)}" width="{w}" height="{h}" fetchpriority="high" decoding="async">'
    return (f'<img src="{R}assets/cevora-{k}.webp" srcset="{R}assets/cevora-{k}-960.webp 960w, {R}assets/cevora-{k}.webp {w}w" '
            f'sizes="(max-width: 1212px) 100vw, 1180px" alt="{E(alt)}" width="{w}" height="{h}" fetchpriority="high" decoding="async">')


def links(lang, R, here=None):
    groups = {}
    for key, slug, _, g, T in PAGES:
        if slug != here:
            groups.setdefault(g, []).append(f'<a href="{R}{"ar/" if lang == "ar" else ""}{slug}/">{E(T[lang]["nav"])}</a>')
    U = UI[lang]
    return "".join(f'<div><h3>{U[n]}</h3>{"".join(groups[g])}</div>' for g, n in (("type", "types"), ("feature", "features"), ("guide", "guides")) if g in groups)


def navdd(lang, R):
    """Phone menu: a <details> group inside the menu."""
    return f'<details class="navdd"><summary>{UI[lang]["sol"]}</summary><div class="navdd-panel">{links(lang, R)}</div></details>'


def navbtn(lang):
    return f'<button class="navdd-btn" type="button" aria-expanded="false" aria-controls="solPanel">{UI[lang]["sol"]}</button>'


def navpanel(lang, R):
    """Top-bar menu panel, placed after </header> because the glass bar clips anything inside it."""
    return (f'<div class="navdd-panel" id="solPanel">{links(lang, R)}</div>'
            '<script>(function(){var b=document.querySelector(".navdd-btn"),p=document.getElementById("solPanel");if(!b||!p)return;'
            'p.querySelectorAll("h3,a").forEach(function(x,i){x.style.setProperty("--i",i)});function s(o){if(o){var r=b.getBoundingClientRect();p.style.setProperty("--ox",(r.left+r.width/2-(p.offsetLeft-p.offsetWidth/2))+"px")}p.classList.toggle("open",o);b.setAttribute("aria-expanded",o)}function on(){return p.classList.contains("open")}'
            'b.addEventListener("click",function(e){e.stopPropagation();s(!on())});'
            'document.addEventListener("click",function(e){if(on()&&!p.contains(e.target))s(false)});'
            'document.addEventListener("keydown",function(e){if(e.key==="Escape"&&on()){s(false);b.focus()}})})()</script>')


def splice_after(text, start, end, block, pattern):
    """Replace start..end markers, or insert the block right after the first regex match on the first run."""
    if start in text:
        return re.sub(re.escape(start) + ".*?" + re.escape(end), lambda m: start + block + end, text, flags=re.S)
    text, n = re.subn(pattern, lambda m: m.group(0) + start + block + end, text, count=1, flags=re.S)
    assert n == 1, f"anchor missing: {pattern}"
    return text


def page(lang, key, slug, k, T):
    U, P = UI[lang], T[lang]
    R = "../../" if lang == "ar" else "../"
    home = f'{R}{"ar/" if lang == "ar" else ""}'
    other = f'{R}{"" if lang == "ar" else "ar/"}{slug}/'
    me = url(lang, slug)
    ld = [{"@context": "https://schema.org", "@type": "WebPage", "name": P["title"], "description": P["desc"], "url": me, "inLanguage": lang,
           "isPartOf": {"@type": "WebSite", "name": "Ceevora POS", "url": SITE}, "about": {"@type": "SoftwareApplication", "@id": SITE + "#app", "name": "Ceevora POS", "url": SITE},
           "publisher": {"@id": SITE + "#org"}, "primaryImageOfPage": url("en") + ("assets/ar/cevora-%s-1600.webp" % k if lang == "ar" else "assets/cevora-%s.webp" % k)},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": U["home"], "item": url(lang)},
              {"@type": "ListItem", "position": 2, "name": P["nav"], "item": me}]},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
              {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in P["faq"]]}]
    if key == "about":
        ld[0]["@type"] = "AboutPage"
    if key in ARTICLE:
        ld[0]["@type"] = "Article"; ld[0]["headline"] = P["h1"]; ld[0]["author"] = {"@id": SITE + "#org"}; ld[0]["dateModified"] = ARTICLE[key]
    og = f"{SITE}assets/og-{lang}.jpg?v=3"
    pts = "".join(f'<article class="mod"><h3>{E(h)}</h3><p>{E(p)}</p></article>' for h, p in P["points"])
    faq = "".join(f"<details><summary>{E(q)}</summary><p>{E(a)}</p></details>" for q, a in P["faq"])
    src = f'<p class="intro" style="margin-top:28px"><a href="{P["src"][1]}" rel="noopener">{E(P["src"][0])}</a></p>' if "src" in P else ""
    return f"""<!doctype html>
<html lang="{lang}" dir="{"rtl" if lang == "ar" else "ltr"}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{E(P["title"])}</title>
<meta name="description" content="{E(P["desc"])}">
<link rel="canonical" href="{me}">
<link rel="alternate" hreflang="en" href="{url("en", slug)}">
<link rel="alternate" hreflang="ar" href="{url("ar", slug)}">
<link rel="alternate" hreflang="x-default" href="{url("en", slug)}">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta property="og:type" content="{"article" if key in ARTICLE else "website"}"><meta property="og:site_name" content="Ceevora POS"><meta property="og:url" content="{me}">
<meta property="og:title" content="{E(P["title"])}"><meta property="og:description" content="{E(P["desc"])}">
<meta property="og:image" content="{og}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:locale" content="{"ar_SA" if lang == "ar" else "en_US"}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{og}">
<meta name="theme-color" content="#0b2629" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#000000" media="(prefers-color-scheme: dark)">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="{R}favicon.ico?v=2" sizes="any"><link rel="icon" href="{R}assets/favicon.svg?v=2" type="image/svg+xml"><link rel="apple-touch-icon" href="{R}assets/apple-touch-icon.png?v=2">
<script>(function(){{try{{var t=localStorage.getItem("theme");if(t==="light"||t==="dark")document.documentElement.dataset.theme=t}}catch(e){{}}}})()</script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&display=swap" rel="stylesheet" media="print" onload="this.media='all'">
<link rel="stylesheet" href="{R}style.css?v=20261204g">
<style>.nav-end{{margin-inline-start:auto}}.hero h1{{margin-bottom:18px}}.hero-shot img{{--tilt:0deg}}.hero .wrap+.wrap{{margin-top:36px}}.hero h1{{margin-top:8px}}.lp-links{{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:24px}}.lp-links a{{display:block;padding:4px 0}}.lp-links h3{{margin:0 0 6px;font-size:.95rem}}.foot-grid h3{{margin:0 0 10px;font-size:.95rem}}</style>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<script defer src="{R}assets/hit.js?v=1"></script>
</head>
<body>
<a class="skip" href="#main">{"تخطَّ إلى المحتوى" if lang == "ar" else "Skip to content"}</a>
<header class="nav lg lg-bar" id="top">
  <a href="{home}" class="brand" aria-label="Ceevora POS {U["home"]}"><img class="logo-l" src="{R}assets/logo.svg" alt="Ceevora" width="130" height="30"><img class="logo-d" src="{R}assets/logo-dark.svg" alt="" width="130" height="30"></a>
  <div class="nav-end">
    <a class="navhome" href="{home}" aria-label="{U["home"]}" title="{U["home"]}"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M4 10.5 12 4l8 6.5V19a1 1 0 0 1-1 1h-4.5v-5.5h-5V20H5a1 1 0 0 1-1-1z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/></svg></a>
    {navbtn(lang)}
    <a class="lang lg-chip" href="{other}" lang="{U["olang"]}" hreflang="{U["olang"]}" aria-label="{U["other"]}" onclick="try{{localStorage.setItem('lang','{U["olang"]}')}}catch(e){{}}"><img src="{R}assets/flags/{U["flag"]}.svg" alt="" width="27" height="18"><span>{U["other"]}</span></a>
    <a class="btn btn-solid nav-cta" href="{home}#contact">{U["demo"]}</a>
  </div>
</header>
{navpanel(lang, R)}
<main id="main">
<section class="hero">
  <div class="blobs" aria-hidden="true"><i></i></div>
  <div class="wrap">
    <h1>{E(P["h1"])}</h1>
    <p class="lead">{E(P["lead"])}</p>
    <div class="ctas"><a class="btn btn-solid" href="{home}#contact" data-note="{E(P["nav"])}">{U["demo"]}</a><a class="btn lg lg-btn" href="{home}#video">{U["tour"]}</a></div>
  </div>
  <div class="wrap"><figure class="hero-shot lg lg-pane">{shot(lang, k, R, U["shot"] + ": " + P["nav"])}</figure></div>
</section>
<section class="sec light"><div class="wrap"><h2>{U["check" if key in ("choose", "wave25") else "what"]}</h2><div class="grid">{pts}</div>{src}</div></section>
<section class="sec" id="faq"><div class="wrap"><h2>{U["faq"]}</h2>{faq}</div></section>
<section class="sec dark"><div class="blobs" aria-hidden="true"><i></i></div><div class="wrap"><h2>{U["cta_t"]}</h2><p class="intro">{U["cta_b"]}</p><div class="ctas"><a class="btn btn-solid" href="{home}#contact">{U["demo"]}</a></div></div></section>
<section class="sec"><div class="wrap"><h2>{U["more"]}</h2><div class="lp-links">{links(lang, R, slug)}</div></div></section>
</main>
<footer class="foot">
  <div class="wrap foot-grid">
    <div><img class="logo-l" src="{R}assets/logo.svg" alt="Ceevora" width="120" height="28" loading="lazy"><img class="logo-d" src="{R}assets/logo-dark.svg" alt="" width="120" height="28" loading="lazy"><p>{U["tag"]}</p></div>
    <div><h3>{U["contact"]}</h3><a href="{home}#contact">{U["demo"]}</a><a href="mailto:info@ceevora.com">info@ceevora.com</a></div>
  </div>
  <p class="wrap copy"><span class="rights"><bdi>© 2027 Ceevora.</bdi> {U["rights"]}</span></p>
</footer>
</body>
</html>
"""


def splice(text, start, end, block, before):
    """Replace start..end markers, or insert the block before `before` on the first run."""
    if start in text:
        return re.sub(re.escape(start) + ".*?" + re.escape(end), lambda m: start + block + end, text, flags=re.S)
    assert before in text, f"anchor missing: {before}"
    return text.replace(before, start + block + end + before, 1)


if __name__ == "__main__":
    for key, slug, k, g, T in PAGES:
        for lang in ("en", "ar"):
            assert Path(f"assets/{'ar/' if lang == 'ar' else ''}cevora-{k}{'-1600' if lang == 'ar' else ''}.webp").exists(), (lang, k)
            d = Path(("ar/" if lang == "ar" else "") + slug)
            d.mkdir(parents=True, exist_ok=True)
            (d / "index.html").write_text(page(lang, key, slug, k, T), encoding="utf-8", newline="\n")
    # home footers link to every landing page (internal links are how Google finds and ranks them)
    for f, lang in (("index.html", "en"), ("ar/index.html", "ar")):
        p = Path(f)
        R = "../" if lang == "ar" else ""
        t = splice(p.read_text(encoding="utf-8"), "<!--lp-->", "<!--/lp-->", links(lang, R), '<div><h4 data-t="help">')
        # the same pages in the top bar (desktop) and the phone menu
        t = splice_after(t, "<!--nd-->", "<!--/nd-->", navbtn(lang), r'<nav class="nav-links"[^>]*>(?:\s*<a [^>]*>[^<]*</a>){2}')
        t = splice_after(t, "<!--nm-->", "<!--/nm-->", navdd(lang, R), r'<nav class="mnav[^>]*>(?:\s*<a [^>]*>[^<]*</a>){2}')
        t = splice_after(t, "<!--np-->", "<!--/np-->", navpanel(lang, R), r'</header>')
        p.write_text(t, encoding="utf-8", newline="\n")
    # sitemap: one <url> per page pair with hreflang
    sm = Path("sitemap.xml")
    urls = "".join(
        f'\n  <url><loc>{url(lang, slug)}</loc><lastmod>{ARTICLE.get(key) or MODIFIED.get(key, "2026-12-04")}</lastmod>'
        f'<xhtml:link rel="alternate" hreflang="en" href="{url("en", slug)}"/><xhtml:link rel="alternate" hreflang="ar" href="{url("ar", slug)}"/>'
        f'<xhtml:link rel="alternate" hreflang="x-default" href="{url("en", slug)}"/></url>'
        for key, slug, _, _, _ in PAGES for lang in ("en", "ar"))
    sm.write_text(splice(sm.read_text(encoding="utf-8"), "<!--lp-->", "<!--/lp-->", urls + "\n", "</urlset>"), encoding="utf-8", newline="\n")
    ll = Path("llms.txt")
    lst = "\n## Pages\n\n" + "".join(f'- {T["en"]["nav"]}: {url("en", slug)} (Arabic: {url("ar", slug)})\n' for _, slug, _, _, T in PAGES)
    ll.write_text(splice(ll.read_text(encoding="utf-8"), "<!--lp-->", "<!--/lp-->", lst, "## Media"), encoding="utf-8", newline="\n")
    print(f"wrote {len(PAGES) * 2} landing pages")
