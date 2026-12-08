/// English / Bangla text for the screens a new learner meets first: onboarding, paywall, errors.
///
/// Deliberately small and explicit (no code generation). Add a key to BOTH maps; a missing Bangla
/// entry falls back to English so a half-translated screen never shows a raw key.
library;

class AppStrings {
  /// 'en' or 'bn'. Set by AuthProvider whenever the profile loads or changes.
  static String lang = 'en';

  static String t(String key) {
    final table = lang == 'bn' ? _bn : _en;
    return table[key] ?? _en[key] ?? key;
  }

  static const Map<String, String> _en = {
    // onboarding
    'ob.title': "Let's plan your IELTS",
    'ob.subtitle': 'Two quick questions, then you will try a real speaking answer.',
    'ob.which': 'Which IELTS?',
    'ob.academic': 'Academic',
    'ob.general': 'General Training',
    'ob.target': 'Your target band',
    'ob.next': 'Next',
    'ob.back': 'Back',
    'ob.exam_title': 'When is your exam?',
    'ob.exam_sub': 'We count down the days and plan your weeks around it.',
    'ob.choose_date': 'Choose exam date',
    'ob.no_date': 'I do not have a date yet',
    'ob.minutes': 'Minutes a day',
    'ob.bangla_help': 'Bangla help (বাংলা সাহায্য)',
    'ob.bangla_help_sub': 'Turn off anytime for pure English',
    'ob.speak_title': 'Try a real answer',
    'ob.speak_sub': 'Speak for about 20 seconds. You get a band estimate and one way to improve.',
    'ob.tap_answer': 'Tap and answer',
    'ob.tap_finish': 'Tap to finish',
    'ob.skip': 'Skip for now',
    'ob.estimate': 'Your speaking estimate',
    'ob.need_more': 'We need a little more',
    'ob.upgrade': 'One upgrade',
    'ob.start_plan': 'Start my plan',
    'ob.disclaimer': 'An AI estimate from what you said. Pronunciation is not scored yet. Not an official IELTS result.',
    // paywall
    'pw.title': 'IELTS Pass',
    'pw.default_reason': 'More speaking and writing marks every day, full mocks and every character.',
    'pw.days': 'days',
    'pw.not_now': 'Not now',
    'pw.submit': 'Submit for activation',
    'pw.trx_label': 'Transaction ID',
    'pw.checked_by_hand': 'We check each payment by hand, usually within a few hours.',
    'pw.not_on': 'Paying in the app is not switched on yet. Please check back soon.',
    'pw.trx_short': 'Enter the Transaction ID from your bKash/Nagad message (8+ characters).',
    // errors
    'err.generic': 'Something went wrong. Please try again.',
    'err.offline': 'No connection. Check your internet and try again.',
    'err.auth': 'Please restart the app and try again.',
    'err.busy': 'This feature is busy right now. Please try again in a minute.',
    'err.server': 'Something went wrong on our side. Please try again.',
    'err.failed': 'That did not work. Please try again.',
    'err.retry': 'Try again',
    // settings
    'set.language': 'Language',
  };

  static const Map<String, String> _bn = {
    'ob.title': 'চলুন আপনার IELTS পরিকল্পনা করি',
    'ob.subtitle': 'দুটি ছোট প্রশ্ন, তারপর একটি সত্যিকারের স্পিকিং উত্তর দিয়ে দেখুন।',
    'ob.which': 'কোন IELTS?',
    'ob.academic': 'অ্যাকাডেমিক',
    'ob.general': 'জেনারেল ট্রেনিং',
    'ob.target': 'আপনার লক্ষ্য ব্যান্ড',
    'ob.next': 'পরবর্তী',
    'ob.back': 'পেছনে',
    'ob.exam_title': 'আপনার পরীক্ষা কবে?',
    'ob.exam_sub': 'আমরা দিন গুনব এবং সেই অনুযায়ী আপনার সপ্তাহ সাজাব।',
    'ob.choose_date': 'পরীক্ষার তারিখ বাছাই করুন',
    'ob.no_date': 'এখনও তারিখ ঠিক হয়নি',
    'ob.minutes': 'প্রতিদিন কত মিনিট',
    'ob.bangla_help': 'বাংলা সাহায্য',
    'ob.bangla_help_sub': 'যেকোনো সময় বন্ধ করে শুধু ইংরেজি রাখতে পারেন',
    'ob.speak_title': 'একটি সত্যিকারের উত্তর দিন',
    'ob.speak_sub': 'প্রায় ২০ সেকেন্ড বলুন। আপনি একটি ব্যান্ড অনুমান এবং উন্নতির একটি উপায় পাবেন।',
    'ob.tap_answer': 'ট্যাপ করে উত্তর দিন',
    'ob.tap_finish': 'শেষ করতে ট্যাপ করুন',
    'ob.skip': 'এখন থাক',
    'ob.estimate': 'আপনার স্পিকিং অনুমান',
    'ob.need_more': 'আরেকটু বলতে হবে',
    'ob.upgrade': 'একটি উন্নতির উপায়',
    'ob.start_plan': 'আমার পরিকল্পনা শুরু করুন',
    'ob.disclaimer': 'আপনার কথার ওপর ভিত্তি করে এআই-এর অনুমান। উচ্চারণ এখনও মূল্যায়ন হয় না। এটি অফিসিয়াল IELTS ফলাফল নয়।',
    'pw.title': 'IELTS পাস',
    'pw.default_reason': 'প্রতিদিন আরও স্পিকিং ও রাইটিং মূল্যায়ন, পূর্ণ মক টেস্ট এবং সব চরিত্র।',
    'pw.days': 'দিন',
    'pw.not_now': 'এখন না',
    'pw.submit': 'চালু করার জন্য জমা দিন',
    'pw.trx_label': 'ট্রানজেকশন আইডি',
    'pw.checked_by_hand': 'আমরা প্রতিটি পেমেন্ট নিজে যাচাই করি, সাধারণত কয়েক ঘণ্টার মধ্যে।',
    'pw.not_on': 'অ্যাপে পেমেন্ট এখনও চালু হয়নি। একটু পরে আবার দেখুন।',
    'pw.trx_short': 'আপনার বিকাশ/নগদ মেসেজ থেকে ট্রানজেকশন আইডি দিন (কমপক্ষে ৮ অক্ষর)।',
    'err.generic': 'কিছু একটা সমস্যা হয়েছে। আবার চেষ্টা করুন।',
    'err.offline': 'ইন্টারনেট সংযোগ নেই। সংযোগ দেখে আবার চেষ্টা করুন।',
    'err.auth': 'অ্যাপটি বন্ধ করে আবার চালু করুন।',
    'err.busy': 'এই সুবিধাটি এখন ব্যস্ত। এক মিনিট পর আবার চেষ্টা করুন।',
    'err.server': 'আমাদের দিকে একটি সমস্যা হয়েছে। আবার চেষ্টা করুন।',
    'err.failed': 'কাজটি হয়নি। আবার চেষ্টা করুন।',
    'err.retry': 'আবার চেষ্টা করুন',
    'set.language': 'ভাষা',
  };

  /// Keys present in English but missing in Bangla (used by a test so the two stay in step).
  static List<String> missingInBangla() => [for (final k in _en.keys) if (!_bn.containsKey(k)) k];
}
