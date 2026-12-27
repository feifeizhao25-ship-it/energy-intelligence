/// Locale ids for the OS speech recognizer and the OS text-to-speech engine.
class VoiceLocale {
  const VoiceLocale({required this.recognitionId, required this.ttsLanguage});

  /// BCP-47 id with an underscore, as `speech_to_text` expects (`zh_CN`).
  final String recognitionId;

  /// BCP-47 id with a hyphen, as `flutter_tts` expects (`zh-CN`).
  final String ttsLanguage;

  static const chinese = VoiceLocale(recognitionId: 'zh_CN', ttsLanguage: 'zh-CN');
  static const english = VoiceLocale(recognitionId: 'en_US', ttsLanguage: 'en-US');
}

/// Strips Markdown so the speaker does not read hashes, stars or link URLs.
String speakableText(String raw) {
  var text = raw;
  text = text.replaceAll(RegExp(r'```[\s\S]*?```'), ' ');
  text = text.replaceAllMapped(RegExp(r'`([^`]+)`'), (m) => m[1]!);
  text = text.replaceAll(RegExp(r'!\[[^\]]*]\([^)]*\)'), ' ');
  text = text.replaceAllMapped(RegExp(r'\[([^\]]+)]\([^)]*\)'), (m) => m[1]!);
  text = text.replaceAll(RegExp(r'https?://[^\s，。；）)]+'), '（网址见屏幕）');
  text = text.replaceAll(RegExp(r'\s*\[(\d{1,2})]'), '');
  text = text.replaceAll(RegExp(r'^#{1,6}\s+', multiLine: true), '');
  text = text.replaceAll(RegExp(r'[*_~>#]'), '');
  return text.replaceAll(RegExp(r'\s+'), ' ').trim();
}

/// Joins text already in the composer with the current recognition hypothesis.
/// Partials replace the hypothesis; they do not stack on top of each other.
String composeDictation(String base, String heard) {
  final kept = base.trimRight();
  final words = heard.trim();
  if (words.isEmpty) return kept;
  if (kept.isEmpty) return words;
  return '$kept $words';
}
