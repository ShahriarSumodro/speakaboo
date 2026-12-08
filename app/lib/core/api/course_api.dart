part of 'api_service.dart';

/// The IELTS journey: overview, classes, answers and AI re-explanations.
extension CourseApi on ApiService {
  /// The IELTS journey as a book: Parts, Chapters, written days, progress and the learner's notebook.
  Future<JourneyOverview> getJourney(String courseId) async => JourneyOverview.fromJson(
      await _getJson(Uri.parse('$baseUrl/api/course/$courseId/journey'), 'Could not load your journey'));

  Future<TopicContent> getCourseTopic(String courseId, String topicId) async => TopicContent.fromJson(
      await _getJson(Uri.parse('$baseUrl/api/course/$courseId/topics/$topicId'), 'Could not load this lesson'));

  Future<AnswerResult> submitCourseAnswer({
    required String courseId,
    required String topicId,
    required String groupId,
    required String variantId,
    required String answer,
    required String style,
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/course/answer'),
        headers: _headers(),
        body: jsonEncode({
          'course_id': courseId,
          'topic_id': topicId,
          'group_id': groupId,
          'variant_id': variantId,
          'answer': answer,
          'style': style,
        }),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException(_serverDetail(response, 'Could not check your answer'), response.statusCode);
    }
    return AnswerResult.fromJson(jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>);
  }

  /// AI re-explains a topic. mode: simpler | example | why_wrong. Capped per day by the server.
  Future<String> explainCourseTopic({
    required String courseId,
    required String topicId,
    required String mode,
    String? groupId,
    String? variantId,
    String learnerAnswer = '',
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/course/explain'),
        headers: _headers(),
        body: jsonEncode({
          'course_id': courseId,
          'topic_id': topicId,
          'mode': mode,
          'group_id': groupId,
          'variant_id': variantId,
          'learner_answer': learnerAnswer,
        }),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException(_serverDetail(response, 'Could not get an explanation'), response.statusCode);
    }
    return (jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>)['explanation'] as String;
  }
}
