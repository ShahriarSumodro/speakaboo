part of 'api_service.dart';

/// Band trend, mocks, question bank, bookmarks, mistakes and progress analytics.
extension ExamsApi on ApiService {
  Future<BandTrend> getBandTrend() async =>
      BandTrend.fromJson(await _getJson(Uri.parse('$baseUrl/api/progress/band-trend'), 'Could not load your progress'));

  /// Filterable Question Bank across Listening, Reading, Writing, Speaking & Content Studio.
  Future<List<QuestionBankItem>> getQuestionBank({
    String? skill,
    String? examType,
    String? questionType,
    String? query,
  }) async {
    final qp = <String, String>{
      if (skill != null && skill.isNotEmpty) 'skill': skill,
      if (examType != null && examType.isNotEmpty) 'exam_type': examType,
      if (questionType != null && questionType.isNotEmpty)
        'question_type': questionType,
      if (query != null && query.isNotEmpty) 'query': query,
    };
    final uri = Uri.parse('$baseUrl/api/exams/question-bank')
        .replace(queryParameters: qp);
    final response = await _sendWithAuthRetry(
      () => _client.get(uri, headers: _headers()),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load Question Bank', response.statusCode);
    }
    final data =
        jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return (data['items'] as List<dynamic>? ?? const [])
        .map((e) => QuestionBankItem.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  /// Load 4 Academic + 4 General Full Mocks plus Section Mocks.
  Future<MocksCatalogResponse> getMocksCatalog({String? examType}) async {
    final uri = Uri.parse('$baseUrl/api/exams/mocks').replace(
      queryParameters: {
        if (examType != null && examType.isNotEmpty) 'exam_type': examType,
      },
    );
    final response = await _sendWithAuthRetry(
      () => _client.get(uri, headers: _headers()),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load Mocks catalog', response.statusCode);
    }
    return MocksCatalogResponse.fromJson(
      jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>,
    );
  }

  /// Calculate & save official IELTS overall band score across 4 skills.
  Future<FullMockScoreResult> submitFullMockScore({
    required String userId,
    required String mockId,
    double? listeningBand,
    double? readingBand,
    double? writingBand,
    double? speakingBand,
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/exams/full-mock/score'),
        headers: _headers(),
        body: jsonEncode({
          'user_id': userId,
          'mock_id': mockId,
          if (listeningBand != null) 'listening_band': listeningBand,
          if (readingBand != null) 'reading_band': readingBand,
          if (writingBand != null) 'writing_band': writingBand,
          if (speakingBand != null) 'speaking_band': speakingBand,
        }),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to score full mock', response.statusCode);
    }
    return FullMockScoreResult.fromJson(
      jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>,
    );
  }

  /// List user bookmarks in the Question Bank.
  Future<List<QuestionBookmark>> getBookmarks(String userId,
      {String? skill}) async {
    final uri = Uri.parse('$baseUrl/api/exams/bookmarks/$userId').replace(
      queryParameters: {
        if (skill != null && skill.isNotEmpty) 'skill': skill,
      },
    );
    final response = await _sendWithAuthRetry(
      () => _client.get(uri, headers: _headers()),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load bookmarks', response.statusCode);
    }
    final data =
        jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return (data['bookmarks'] as List<dynamic>? ?? const [])
        .map((e) => QuestionBookmark.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  /// Save a question bookmark.
  Future<QuestionBookmark> createBookmark({
    required String userId,
    required String itemId,
    required String skill,
    required String examType,
    required String questionType,
    required String title,
    String notes = '',
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/exams/bookmarks'),
        headers: _headers(),
        body: jsonEncode({
          'user_id': userId,
          'item_id': itemId,
          'skill': skill,
          'exam_type': examType,
          'question_type': questionType,
          'title': title,
          'notes': notes,
        }),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to save bookmark', response.statusCode);
    }
    return QuestionBookmark.fromJson(
      jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>,
    );
  }

  /// Remove a question bookmark.
  Future<void> deleteBookmark(String userId, String itemId) async {
    final response = await _sendWithAuthRetry(
      () => _client.delete(
        Uri.parse('$baseUrl/api/exams/bookmarks/$userId/$itemId'),
        headers: _headers(),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to remove bookmark', response.statusCode);
    }
  }

  /// Fetch real wrong Listening/Reading questions & Writing/Speaking error slips.
  Future<List<ExamMistakeItem>> getMyMistakes(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(
        Uri.parse('$baseUrl/api/exams/mistakes/$userId'),
        headers: _headers(),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load mistake queue', response.statusCode);
    }
    final data =
        jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return (data['mistakes'] as List<dynamic>? ?? const [])
        .map((e) => ExamMistakeItem.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  /// Mark a mistake item resolved/reopened.
  Future<void> resolveExamMistake({
    required String userId,
    required String skill,
    required String questionId,
    required bool resolved,
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/exams/mistakes/resolve'),
        headers: _headers(),
        body: jsonEncode({
          'user_id': userId,
          'skill': skill,
          'question_id': questionId,
          'resolved': resolved,
        }),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to update mistake status', response.statusCode);
    }
  }

  /// Fetch comprehensive Progress Analytics & Asia/Dhaka exam countdown.
  Future<ExamProgressAnalytics> getExamProgress(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(
        Uri.parse('$baseUrl/api/exams/progress/$userId'),
        headers: _headers(),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load exam progress', response.statusCode);
    }
    return ExamProgressAnalytics.fromJson(
      jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>,
    );
  }
}
