/// Audio service for recording and playback.
library;

import 'dart:async';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:record/record.dart';
import 'package:audioplayers/audioplayers.dart';
import 'package:path_provider/path_provider.dart';

/// States of the audio service.
enum AudioState {
  idle,
  recording,
  processing,
  playing,
  error,
}

/// Service for managing audio recording and playback.
class AudioService extends ChangeNotifier {
  AudioRecorder? _recorder;
  AudioPlayer? _player;
  FlutterTts? _tts;
  bool _ttsInitialized = false;

  AudioState _state = AudioState.idle;
  String? _errorMessage;
  bool _playbackFailed = false;
  bool _contextSet = false;

  /// True when the last playAudio/playChunks call could not play any sound,
  /// so the caller should fall back to the on-device voice.
  bool get playbackFailed => _playbackFailed;

  AudioState get state => _state;
  String? get errorMessage => _errorMessage;
  bool get isRecording => _state == AudioState.recording;
  bool get isPlaying => _state == AudioState.playing;

  AudioRecorder _getRecorder() => _recorder ??= AudioRecorder();

  AudioPlayer _getPlayer() {
    if (_player == null) {
      _player = AudioPlayer();
      _player!.onPlayerComplete.listen((_) {
        _state = AudioState.idle;
        notifyListeners();
      });
    }
    return _player!;
  }

  FlutterTts _getTts() => _tts ??= FlutterTts();

  /// Start recording audio.
  Future<bool> startRecording() async {
    try {
      final recorder = _getRecorder();
      if (!await recorder.hasPermission()) {
        _errorMessage = 'Microphone permission denied';
        _state = AudioState.error;
        notifyListeners();
        return false;
      }

      final dir = await getTemporaryDirectory();
      final path = '${dir.path}/speakaboo_recording.wav';

      await recorder.start(
        const RecordConfig(
          encoder: AudioEncoder.wav,
          sampleRate: 16000,
          numChannels: 1,
          bitRate: 256000,
        ),
        path: path,
      );

      _state = AudioState.recording;
      _errorMessage = null;
      notifyListeners();
      return true;
    } catch (e) {
      _errorMessage = 'Failed to start recording: $e';
      _state = AudioState.error;
      notifyListeners();
      return false;
    }
  }

  /// Stop recording and return the audio bytes.
  Future<Uint8List?> stopRecording() async {
    try {
      final path = await _getRecorder().stop();
      _state = AudioState.idle;
      notifyListeners();

      if (path != null) {
        final file = File(path);
        if (await file.exists()) {
          return await file.readAsBytes();
        }
      }
      return null;
    } catch (e) {
      _errorMessage = 'Failed to stop recording: $e';
      _state = AudioState.error;
      notifyListeners();
      return null;
    }
  }

  /// Route sound to the loudspeaker with audio focus (after recording, Android
  /// can otherwise leave output on a silent/earpiece route).
  Future<void> _ensureAudioContext(AudioPlayer player) async {
    if (_contextSet || kIsWeb) return;
    try {
      await player.setAudioContext(AudioContextConfig(
        route: AudioContextConfigRoute.speaker,
        focus: AudioContextConfigFocus.gain,
        respectSilence: false,
        stayAwake: false,
      ).build());
      _contextSet = true;
    } catch (e) {
      debugPrint('[AudioService] setAudioContext failed: $e');
    }
  }

  /// Play audio from bytes and wait until playback completes (or times out).
  /// Returns false (and sets [playbackFailed]) if nothing could be played.
  Future<bool> playAudio(Uint8List audioBytes, {Duration timeout = const Duration(seconds: 20)}) async {
    try {
      _state = AudioState.playing;
      notifyListeners();

      final player = _getPlayer();
      await _ensureAudioContext(player);
      await player.setVolume(1.0);

      final Source source;
      if (kIsWeb) {
        source = BytesSource(audioBytes, mimeType: 'audio/wav');
      } else {
        final dir = await getTemporaryDirectory();
        final path = '${dir.path}/speakaboo_playback_${DateTime.now().microsecondsSinceEpoch}.wav';
        await File(path).writeAsBytes(audioBytes);
        source = DeviceFileSource(path);
      }

      final completer = Completer<void>();
      late StreamSubscription<void> sub;
      sub = player.onPlayerComplete.listen((_) {
        if (!completer.isCompleted) completer.complete();
        sub.cancel();
      });

      await player.play(source);
      await completer.future.timeout(
        timeout,
        onTimeout: () {
          sub.cancel();
        },
      );
      _state = AudioState.idle;
      notifyListeners();
      return true;
    } catch (e) {
      debugPrint('[AudioService] playAudio failed: $e');
      _playbackFailed = true;
      _errorMessage = 'Failed to play audio: $e';
      _state = AudioState.idle;
      notifyListeners();
      return false;
    }
  }

  /// Play multiple WAV chunks sequentially so separate RIFF headers are respected.
  /// If any chunk fails, [playbackFailed] is set so the caller can speak on-device.
  Future<void> playChunks(List<Uint8List> chunks) async {
    _playbackFailed = false;
    if (chunks.isEmpty) return;
    for (final chunk in chunks) {
      if (chunk.isEmpty) continue;
      if (!await playAudio(chunk)) return;
    }
  }

  /// Speak text using Android/iOS built-in on-device TTS engine (real voice fallback).
  Future<bool> speakOnDevice(String text, {double speed = 1.0}) async {
    if (text.trim().isEmpty) return false;
    try {
      _state = AudioState.playing;
      notifyListeners();
      final tts = _getTts();
      if (!_ttsInitialized) {
        await tts.setLanguage('en-US').timeout(const Duration(seconds: 2));
        await tts.awaitSpeakCompletion(true).timeout(const Duration(seconds: 2));
        _ttsInitialized = true;
      }
      final clampedRate = (speed * 0.5).clamp(0.25, 0.9);
      await tts.setSpeechRate(clampedRate).timeout(const Duration(seconds: 2));
      await tts.speak(text).timeout(const Duration(seconds: 25));
      _state = AudioState.idle;
      notifyListeners();
      return true;
    } catch (e) {
      debugPrint('[AudioService] speakOnDevice error: $e');
      _state = AudioState.idle;
      notifyListeners();
      return false;
    }
  }

  /// Stop playback.
  Future<void> stopPlayback() async {
    try {
      await _player?.stop();
    } catch (e) {
      debugPrint('[AudioService] stopPlayback player stop error: $e');
    }
    try {
      await _tts?.stop();
    } catch (e) {
      debugPrint('[AudioService] stopPlayback tts stop error: $e');
    }
    _state = AudioState.idle;
    notifyListeners();
  }

  @override
  void dispose() {
    _recorder?.dispose();
    _player?.dispose();
    super.dispose();
  }
}
