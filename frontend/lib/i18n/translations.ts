export type Locale = "en" | "mr" | "hi";

export interface TranslationDictionary {
  brandTagline: string;
  nav: {
    features: string;
    howItWorks: string;
    categories: string;
    pricing: string;
    faq: string;
    dashboardPreview: string;
    login: string;
    startFree: string;
  };
  hero: {
    badge: string;
    title: string;
    subtitle: string;
    primaryCta: string;
    secondaryCta: string;
    note: string;
    previewLabel: string;
  };
  dashboard: {
    welcomeTitle: string;
    welcomeSubtitle: string;
    addProduct: string;
    previewBadge: string;
    overview: string;
    storefront: string;
    products: string;
    customers: string;
    enquiries: string;
    orders: string;
    inventory: string;
    invoices: string;
    aiAssistant: string;
    marketing: string;
    insights: string;
    notifications: string;
    analytics: string;
    support: string;
    settings: string;
    kpiEnquiries: string;
    kpiProducts: string;
    kpiOrders: string;
    kpiCustomers: string;
    kpiActiveProducts: string;
    kpiNewEnquiries: string;
    kpiPendingOrders: string;
    kpiCompletedOrders: string;
    kpiStorefrontViews: string;
    emptyStateTitle: string;
    emptyStateDesc: string;
    quickActionsTitle: string;
    recentActivityTitle: string;
    recentEnquiries: string;
    recentOrders: string;
    noActivityYet: string;
    openStorefront: string;
    retry: string;
    signOut: string;
  };
  storefront: {
    featuredProducts: string;
    allProducts: string;
    allCategories: string;
    outOfStock: string;
    whatsappEnquire: string;
    callNow: string;
    shareStore: string;
    linkCopied: string;
    sendEnquiry: string;
    openingHours: string;
    address: string;
    enquirySuccess: string;
    consentContactLabel: string;
    consentMarketingLabel: string;
    poweredBy: string;
  };
}

export const LOCALE_LABELS: Record<Locale, string> = {
  en: "English",
  mr: "मराठी",
  hi: "हिंदी",
};

export const translations: Record<Locale, TranslationDictionary> = {
  en: {
    brandTagline: "From Local Business to Digital Brand.",
    nav: {
      features: "Features",
      howItWorks: "How It Works",
      categories: "Categories",
      pricing: "Pricing",
      faq: "FAQ",
      dashboardPreview: "Dashboard",
      login: "Login",
      startFree: "Start Free",
    },
    hero: {
      badge: "Built for Indian Local Businesses · English · मराठी · हिंदी",
      title: "Take Your Local Business Online — Simply and Professionally.",
      subtitle:
        "Launch your own digital storefront, manage products, track customer enquiries and orders, and write Marathi, Hindi, or English marketing messages with AI — all in one easy workspace.",
      primaryCta: "Start Free",
      secondaryCta: "Explore Features",
      note: "No coding skills needed · Mobile-first · WhatsApp click-to-chat ready",
      previewLabel: "Illustrative Dashboard Layout Preview (No live customer data)",
    },
    dashboard: {
      welcomeTitle: "Welcome to your LocalLift workspace",
      welcomeSubtitle:
        "Manage your products, customer enquiries, orders, and public storefront from one simple place.",
      addProduct: "Add Product",
      previewBadge: "Connected Workspace",
      overview: "Overview",
      storefront: "Storefront",
      products: "Products",
      customers: "Customers",
      enquiries: "Enquiries",
      orders: "Orders",
      inventory: "Inventory",
      invoices: "Invoices",
      aiAssistant: "AI Assistant",
      marketing: "Marketing Studio",
      insights: "Business Insights",
      notifications: "Notifications",
      analytics: "Analytics",
      support: "Support",
      settings: "Business Settings",
      kpiEnquiries: "Total Enquiries",
      kpiProducts: "Total Products",
      kpiOrders: "Total Orders",
      kpiCustomers: "Customers",
      kpiActiveProducts: "Active Products",
      kpiNewEnquiries: "New Enquiries",
      kpiPendingOrders: "Pending Orders",
      kpiCompletedOrders: "Completed Orders",
      kpiStorefrontViews: "Storefront Views",
      emptyStateTitle: "No live business data yet",
      emptyStateDesc:
        "Start by adding your first product and sharing your storefront link on WhatsApp.",
      quickActionsTitle: "Quick Actions",
      recentActivityTitle: "Recent Activity",
      recentEnquiries: "Recent Enquiries",
      recentOrders: "Recent Orders",
      noActivityYet: "No enquiries or orders recorded yet.",
      openStorefront: "Open Storefront",
      retry: "Retry",
      signOut: "Sign out",
    },
    storefront: {
      featuredProducts: "Featured Products",
      allProducts: "Product Catalogue",
      allCategories: "All",
      outOfStock: "Out of stock",
      whatsappEnquire: "Enquire on WhatsApp",
      callNow: "Call",
      shareStore: "Share",
      linkCopied: "Storefront link copied!",
      sendEnquiry: "Send Enquiry",
      openingHours: "Opening Hours",
      address: "Address",
      enquirySuccess: "Thank you! Your enquiry has been sent to the business.",
      consentContactLabel: "I agree to be contacted regarding this enquiry.",
      consentMarketingLabel: "I optionally agree to receive offers and updates (can withdraw anytime).",
      poweredBy: "Powered by LocalLift",
    },
  },
  mr: {
    brandTagline: "स्थानिक व्यवसायाकडून डिजिटल ब्रँडकडे.",
    nav: {
      features: "वैशिष्ट्ये",
      howItWorks: "कसे कार्य करते",
      categories: "व्यवसाय प्रकार",
      pricing: "किमती",
      faq: "प्रश्नोत्तरे",
      dashboardPreview: "डॅशबोर्ड",
      login: "लॉगिन",
      startFree: "मोफत सुरू करा",
    },
    hero: {
      badge: "भारतीय स्थानिक व्यवसायांसाठी · English · मराठी · हिंदी",
      title: "तुमचा स्थानिक व्यवसाय ऑनलाइन न्या — सोप्या आणि व्यावसायिक पद्धतीने.",
      subtitle:
        "स्वतःचे डिजिटल दुकान तयार करा, प्रॉडक्ट कॅटलॉग ठेवा, ग्राहकांच्या चौकशी व ऑर्डर्स व्यवस्थापित करा आणि AI च्या मदतीने मराठी, हिंदी व इंग्रजीत जाहिरात संदेश लिहा.",
      primaryCta: "मोफत सुरू करा",
      secondaryCta: "वैशिष्ट्ये पहा",
      note: "तांत्रिक ज्ञानाची गरज नाही · मोबाईल-फ्रेंडली · व्हॉट्सॲप लिंक तयार",
      previewLabel: "डॅशबोर्ड नमुना रचना (प्रत्यक्ष ग्राहक डेटा नाही)",
    },
    dashboard: {
      welcomeTitle: "LocalLift डॅशबोर्डवर आपले स्वागत आहे",
      welcomeSubtitle:
        "उत्पादने, ग्राहक चौकशी, ऑर्डर्स आणि डिजिटल दुकान एकाच सोप्या ठिकाणाहून सांभाळा.",
      addProduct: "प्रॉडक्ट जोडा",
      previewBadge: "जोडलेले कार्यक्षेत्र",
      overview: "आढावा",
      storefront: "डिजिटल दुकान",
      products: "उत्पादने",
      customers: "ग्राहक",
      enquiries: "चौकशी",
      orders: "ऑर्डर्स",
      inventory: "स्टॉक",
      invoices: "बिल्स",
      aiAssistant: "AI सहाय्यक",
      marketing: "मार्केटिंग स्टुडिओ",
      insights: "व्यवसाय सल्ले",
      notifications: "सूचना",
      analytics: "विश्लेषण",
      support: "मदत",
      settings: "व्यवसाय सेटिंग्ज",
      kpiEnquiries: "एकूण चौकशी",
      kpiProducts: "एकूण उत्पादने",
      kpiOrders: "एकूण ऑर्डर्स",
      kpiCustomers: "ग्राहक",
      kpiActiveProducts: "सक्रिय उत्पादने",
      kpiNewEnquiries: "नवीन चौकशी",
      kpiPendingOrders: "प्रलंबित ऑर्डर्स",
      kpiCompletedOrders: "पूर्ण ऑर्डर्स",
      kpiStorefrontViews: "स्टोअर भेटी",
      emptyStateTitle: "अद्याप व्यवसाय डेटा उपलब्ध नाही",
      emptyStateDesc:
        "सुरुवात करण्यासाठी तुमचे पहिले प्रॉडक्ट जोडा आणि दुकानाची लिंक व्हॉट्सॲपवर शेअर करा.",
      quickActionsTitle: "जलद कृती",
      recentActivityTitle: "अलीकडील घडामोडी",
      recentEnquiries: "अलीकडील चौकशी",
      recentOrders: "अलीकडील ऑर्डर्स",
      noActivityYet: "अद्याप कोणतीही चौकशी किंवा ऑर्डर नोंदवलेली नाही.",
      openStorefront: "दुकान पहा",
      retry: "पुन्हा प्रयत्न करा",
      signOut: "बाहेर पडा",
    },
    storefront: {
      featuredProducts: "खास उत्पादने",
      allProducts: "प्रॉडक्ट कॅटलॉग",
      allCategories: "सर्व",
      outOfStock: "स्टॉक संपला",
      whatsappEnquire: "व्हॉट्सॲपवर विचारा",
      callNow: "कॉल करा",
      shareStore: "शेअर करा",
      linkCopied: "दुकानाची लिंक कॉपी झाली!",
      sendEnquiry: "चौकशी पाठवा",
      openingHours: "उघडण्याची वेळ",
      address: "पत्ता",
      enquirySuccess: "धन्यवाद! तुमची चौकशी व्यवसायाकडे पाठवली आहे.",
      consentContactLabel: "या चौकशीसाठी माझ्याशी संपर्क साधण्यास माझी संमती आहे.",
      consentMarketingLabel: "ऐच्छिक: मला नवीन ऑफर्सची माहिती पाठवण्यास संमती आहे.",
      poweredBy: "LocalLift द्वारे संचालित",
    },
  },
  hi: {
    brandTagline: "लोकल बिजनेस से डिजिटल ब्रांड तक।",
    nav: {
      features: "सुविधाएं",
      howItWorks: "कैसे काम करता है",
      categories: "बिजनेस श्रेणियां",
      pricing: "प्लान",
      faq: "सामान्य प्रश्न",
      dashboardPreview: "डैशबोर्ड",
      login: "लॉगिन",
      startFree: "मुफ़्त शुरू करें",
    },
    hero: {
      badge: "भारतीय स्थानीय व्यवसायों के लिए · English · मराठी · हिंदी",
      title: "अपने स्थानीय व्यवसाय को ऑनलाइन ले जाएं — सरल और प्रोफेशनल तरीके से।",
      subtitle:
        "अपनी डिजिटल दुकान बनाएं, प्रोडक्ट कैटलॉग संभालें, ग्राहकों की पूछताछ व ऑर्डर ट्रैक करें और AI की मदद से हिंदी, मराठी और अंग्रेज़ी में मार्केटिंग संदेश तैयार करें।",
      primaryCta: "मुफ़्त शुरू करें",
      secondaryCta: "सुविधाएं देखें",
      note: "कोडिंग की ज़रूरत नहीं · मोबाइल-फ्रेंडली · व्हाट्सऐप क्लिक-टू-चैट तैयार",
      previewLabel: "डैशबोर्ड लेआउट प्रीव्यू (लाइव ग्राहक डेटा नहीं)",
    },
    dashboard: {
      welcomeTitle: "LocalLift कार्यक्षेत्र में आपका स्वागत है",
      welcomeSubtitle:
        "अपने प्रोडक्ट्स, ग्राहक पूछताछ, ऑर्डर और डिजिटल दुकान एक ही सरल जगह से संभालें।",
      addProduct: "प्रोडक्ट जोड़ें",
      previewBadge: "जुड़ा हुआ कार्यक्षेत्र",
      overview: "ओवरव्यू",
      storefront: "स्टोरफ्रंट",
      products: "प्रोडक्ट्स",
      customers: "ग्राहक",
      enquiries: "पूछताछ",
      orders: "ऑर्डर",
      inventory: "इन्वेंटरी",
      invoices: "बिल",
      aiAssistant: "AI सहायक",
      marketing: "मार्केटिंग स्टूडियो",
      insights: "बिजनेस इनसाइट्स",
      notifications: "सूचनाएं",
      analytics: "एनालिटिक्स",
      support: "सपोर्ट",
      settings: "बिजनेस सेटिंग्स",
      kpiEnquiries: "कुल पूछताछ",
      kpiProducts: "कुल प्रोडक्ट्स",
      kpiOrders: "कुल ऑर्डर",
      kpiCustomers: "ग्राहक",
      kpiActiveProducts: "सक्रिय प्रोडक्ट्स",
      kpiNewEnquiries: "नई पूछताछ",
      kpiPendingOrders: "पेंडिंग ऑर्डर",
      kpiCompletedOrders: "पूर्ण ऑर्डर",
      kpiStorefrontViews: "स्टोर विज़िट",
      emptyStateTitle: "अभी कोई लाइव डेटा नहीं है",
      emptyStateDesc:
        "शुरुआत करने के लिए अपना पहला प्रोडक्ट जोड़ें और स्टोर लिंक व्हाट्सऐप पर शेयर करें।",
      quickActionsTitle: "त्वरित कार्य",
      recentActivityTitle: "हाल की गतिविधि",
      recentEnquiries: "हाल की पूछताछ",
      recentOrders: "हाल के ऑर्डर",
      noActivityYet: "अभी तक कोई पूछताछ या ऑर्डर दर्ज नहीं है।",
      openStorefront: "स्टोर देखें",
      retry: "फिर प्रयास करें",
      signOut: "लॉग आउट",
    },
    storefront: {
      featuredProducts: "खास प्रोडक्ट्स",
      allProducts: "प्रोडक्ट कैटलॉग",
      allCategories: "सभी",
      outOfStock: "स्टॉक खत्म",
      whatsappEnquire: "व्हाट्सऐप पर पूछें",
      callNow: "कॉल करें",
      shareStore: "शेयर करें",
      linkCopied: "स्टोर लिंक कॉपी हो गया!",
      sendEnquiry: "पूछताछ भेजें",
      openingHours: "खुलने का समय",
      address: "पता",
      enquirySuccess: "धन्यवाद! आपकी पूछताछ व्यवसाय को भेज दी गई है।",
      consentContactLabel: "इस पूछताछ के लिए मुझसे संपर्क करने की सहमति है।",
      consentMarketingLabel: "वैकल्पिक: मुझे नए ऑफ़र और अपडेट भेजने की सहमति है।",
      poweredBy: "LocalLift द्वारा संचालित",
    },
  },
};
