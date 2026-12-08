part of 'api_service.dart';

/// IELTS Speaking, Writing, Listening, Reading and the vocabulary & grammar drills.
extension IeltsApi on ApiService {
  /// Fetch 3-part IELTS Speaking sets and Read-Aloud scripts.
  Future<({List<IeltsSpeakingSet> sets, List<ReadAloudScript> readAloud})> getIeltsSpeakingSets() async {
    final response = await _client.get(
      Uri.parse('$baseUrl/api/ielts-speaking/sets'),
      headers: _headers(),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load IELTS speaking sets', response.statusCode);
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    final sets = (data['sets'] as List<dynamic>? ?? [])
        .map((e) => IeltsSpeakingSet.fromJson(e as Map<String, dynamic>))
        .toList();
    final readAloud = (data['read_aloud_scripts'] as List<dynamic>? ?? [])
        .map((e) => ReadAloudScript.fromJson(e as Map<String, dynamic>))
        .toList();
    return (sets: sets, readAloud: readAloud);
  }

  /// Fetch 'Stuck?' scaffolding hint in Learn mode (400 in Mock mode).
  Future<Map<String, dynamic>> getSpeakingHint({
    required String setId,
    required String part,
    required String mode,
    bool banglaHelpEnabled = true,
  }) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/ielts-speaking/hint'),
      headers: _headers(),
      body: jsonEncode({
        'set_id': setId,
        'part': part,
        'mode': mode,
        'bangla_help_enabled': banglaHelpEnabled,
      }),
    );
    if (response.statusCode != 200) {
      throw ApiException('Hints are unavailable in Mock mode', response.statusCode);
    }
    return jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
  }

  /// Evaluate IELTS Speaking response with 4-criteria honest report & comparison.
  Future<SpeakingEvalResult> evaluateIeltsSpeaking({
    String? userId,
    required String setId,
    required String part,
    required String mode,
    required String prompt,
    required String transcript,
    double durationSeconds = 60.0,
  }) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/ielts-speaking/evaluate'),
      headers: _headers(),
      body: jsonEncode({
        'user_id': userId,
        'set_id': setId,
        'part': part,
        'mode': mode,
        'prompt': prompt,
        'transcript': transcript,
        'duration_seconds': durationSeconds,
      }),
    );
    if (response.statusCode != 200) {
      throw ApiException(_serverDetail(response, 'Failed to evaluate IELTS speaking attempt'), response.statusCode);
    }
    return SpeakingEvalResult.fromJson(jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>);
  }

  /// Transcribe a recorded IELTS Speaking answer with real STT.
  Future<({String transcript, double durationSeconds})> transcribeIeltsSpeaking({
    required Uint8List audioBytes,
    String audioFormat = 'wav',
  }) async {
    final request = http.MultipartRequest(
      'POST',
      Uri.parse('$baseUrl/api/ielts-speaking/transcribe'),
    );
    request.fields['audio_format'] = audioFormat;
    request.files.add(http.MultipartFile.fromBytes('audio', audioBytes, filename: 'answer.$audioFormat'));
    final streamed = await _client.send(request).timeout(AppConfig.requestTimeout);
    final response = await http.Response.fromStream(streamed);
    if (response.statusCode != 200) {
      throw ApiException(_serverDetail(response, 'Could not transcribe your recording'), response.statusCode);
    }
    final body = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return (
      transcript: (body['transcript'] as String?) ?? '',
      durationSeconds: (body['duration_seconds'] as num?)?.toDouble() ?? 0.0,
    );
  }

  /// Generate custom practice prompts for the learner's own real-life situation.
  Future<Map<String, dynamic>> createRealSituationPractice({
    required String situation,
    String goal = '',
    bool banglaHelpEnabled = true,
  }) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/ielts-speaking/real-situation'),
      headers: _headers(),
      body: jsonEncode({
        'situation': situation,
        'goal': goal,
        'bangla_help_enabled': banglaHelpEnabled,
      }),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to prepare real situation practice', response.statusCode);
    }
    return jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
  }

  /// Check mic volume / noise level before a Mock or Part 2 talk.
  Future<Map<String, dynamic>> checkMicrophoneLevel({
    String pcm16Base64 = '',
    double? clientRmsDb,
  }) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/ielts-speaking/mic-check'),
      headers: _headers(),
      body: jsonEncode({
        'pcm16_base64': pcm16Base64,
        'client_rms_db': clientRmsDb,
      }),
    );
    if (response.statusCode != 200) {
      throw ApiException('Mic check failed', response.statusCode);
    }
    return jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
  }

  /// Fetch IELTS Writing tasks (Academic chart/process/map, General letters, Task 2 essays).
  Future<List<WritingTaskItem>> getWritingTasks({String? examType}) async {
    final uri = examType == null
        ? Uri.parse('$baseUrl/api/ielts-writing/tasks')
        : Uri.parse('$baseUrl/api/ielts-writing/tasks?exam_type=$examType');
    final response = await _client.get(uri, headers: _headers());
    if (response.statusCode != 200) {
      throw ApiException('Failed to load writing tasks', response.statusCode);
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return (data['tasks'] as List<dynamic>? ?? [])
        .map((e) => WritingTaskItem.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  /// Evaluate Task 1 or Task 2 writing with 4 criteria, line-by-line fixes, Band 8 sample & rewrite diff.
  Future<WritingEvalResponse> evaluateWriting({
    String? userId,
    required String taskId,
    required String essayText,
  }) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/ielts-writing/evaluate'),
      headers: _headers(),
      body: jsonEncode({
        'user_id': userId,
        'task_id': taskId,
        'essay_text': essayText,
      }),
    );
    if (response.statusCode != 200) {
      throw ApiException(_serverDetail(response, 'Failed to evaluate writing'), response.statusCode);
    }
    return WritingEvalResponse.fromJson(jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>);
  }

  /// List 40-question IELTS Listening tests.
  Future<List<ListeningSummary>> getListeningTests() async {
    final response = await _client.get(
      Uri.parse('$baseUrl/api/ielts-listening/tests'),
      headers: _headers(),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to fetch listening tests', response.statusCode);
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return (data['tests'] as List<dynamic>? ?? [])
        .map((e) => ListeningSummary.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  /// Fetch a 4-part, 40-question Listening paper in 'learn' or 'mock' mode.
  Future<ListeningTestPaper> getListeningTest(String testId, {String mode = 'learn'}) async {
    final response = await _client.get(
      Uri.parse('$baseUrl/api/ielts-listening/tests/$testId?mode=$mode'),
      headers: _headers(),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to fetch listening test', response.statusCode);
    }
    return ListeningTestPaper.fromJson(jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>);
  }

  /// Fetch multi-voice part audio (enforces plays-once in Mock mode).
  Future<Uint8List> getListeningPartAudio({
    String? userId,
    required String testId,
    required int partNumber,
    String mode = 'learn',
  }) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/ielts-listening/part-audio'),
      headers: _headers(),
      body: jsonEncode({
        'user_id': userId,
        'test_id': testId,
        'part_number': partNumber,
        'mode': mode,
      }),
    );
    if (response.statusCode == 409) {
      throw ApiException('Plays once only in Mock mode.', 409);
    }
    if (response.statusCode != 200) {
      throw ApiException(_serverDetail(response, 'Failed to load part audio'), response.statusCode);
    }
    return response.bodyBytes;
  }

  /// Grade Listening answers and return approximate band, transcripts, and explanations.
  Future<ListeningGradeReport> gradeListeningTest({
    String? userId,
    required String testId,
    required String mode,
    required Map<String, String> answers,
  }) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/ielts-listening/grade'),
      headers: _headers(),
      body: jsonEncode({
        'user_id': userId,
        'test_id': testId,
        'mode': mode,
        'answers': answers,
      }),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to grade listening test', response.statusCode);
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return ListeningGradeReport.fromJson((data['report'] as Map<String, dynamic>? ?? {}));
  }

  /// List Academic or General 40-question Reading papers.
  Future<List<ReadingSummary>> getReadingTests({String? examType}) async {
    final uri = examType == null
        ? Uri.parse('$baseUrl/api/ielts-reading/tests')
        : Uri.parse('$baseUrl/api/ielts-reading/tests?exam_type=$examType');
    final response = await _client.get(uri, headers: _headers());
    if (response.statusCode != 200) {
      throw ApiException('Failed to fetch reading tests', response.statusCode);
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return (data['tests'] as List<dynamic>? ?? [])
        .map((e) => ReadingSummary.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  /// Fetch full 3-passage 40-question Reading paper.
  Future<ReadingTestPaper> getReadingTest(String testId) async {
    final response = await _client.get(
      Uri.parse('$baseUrl/api/ielts-reading/tests/$testId'),
      headers: _headers(),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to fetch reading test', response.statusCode);
    }
    return ReadingTestPaper.fromJson(jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>);
  }

  /// Grade Reading answers and return approximate band + proving sentences.
  Future<ReadingGradeReport> gradeReadingTest({
    String? userId,
    required String testId,
    String mode = 'learn',
    required Map<String, String> answers,
  }) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/ielts-reading/grade'),
      headers: _headers(),
      body: jsonEncode({
        'user_id': userId,
        'test_id': testId,
        'mode': mode,
        'answers': answers,
      }),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to grade reading test', response.statusCode);
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return ReadingGradeReport.fromJson((data['report'] as Map<String, dynamic>? ?? {}));
  }

  /// Save passage highlight/note.
  Future<Map<String, dynamic>> saveReadingAnnotation({
    required String userId,
    required String testId,
    required String passageId,
    required String quoteText,
    String noteText = '',
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/ielts-reading/annotations'),
        headers: _headers(),
        body: jsonEncode({
          'user_id': userId,
          'test_id': testId,
          'passage_id': passageId,
          'quote_text': quoteText,
          'note_text': noteText,
        }),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to save highlight', response.statusCode);
    }
    return jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
  }

  /// Fetch Book lessons, 5-word Vocabulary Loops, and 6-step Pronunciation Ladder.
  Future<BookCatalogResponse> getBookCatalog({bool banglaHelpEnabled = true}) async {
    final query = <String, String>{'bangla_help_enabled': banglaHelpEnabled.toString()};
    final uri = Uri.parse('$baseUrl/api/book/catalog').replace(queryParameters: query);
    final response = await _sendWithAuthRetry(
      () => _client.get(uri, headers: _headers()),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load vocabulary & grammar drills', response.statusCode);
    }
    return BookCatalogResponse.fromJson(
      jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>,
    );
  }

  /// Fetch Grammar Path personalized from the learner's real logged mistake patterns.
  Future<GrammarPathResponse> getPersonalizedGrammarPath(
    String userId, {
    bool banglaHelpEnabled = true,
  }) async {
    final uri = Uri.parse('$baseUrl/api/book/grammar/$userId').replace(
      queryParameters: {'bangla_help_enabled': banglaHelpEnabled.toString()},
    );
    final response = await _sendWithAuthRetry(
      () => _client.get(uri, headers: _headers()),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load grammar path', response.statusCode);
    }
    return GrammarPathResponse.fromJson(
      jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>,
    );
  }

  /// Check active reuse of target vocabulary in contextual sentences and enroll into SRS.
  Future<VocabReuseResult> submitVocabLoopReuse({
    String? userId,
    required String loopId,
    required String responseText,
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/book/vocab-loop/reuse'),
        headers: _headers(),
        body: jsonEncode({
          if (userId != null && userId.isNotEmpty) 'user_id': userId,
          'loop_id': loopId,
          'response_text': responseText,
        }),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to verify vocabulary reuse', response.statusCode);
    }
    return VocabReuseResult.fromJson(
      jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>,
    );
  }
}
