/// Learner-facing error text and a retry panel.
///
/// Raw exceptions never reach the screen: they are logged for developers and turned into one
/// plain sentence that says what to do next.
library;

import 'dart:async';
import 'dart:io' show SocketException;

import 'package:flutter/material.dart';

import '../theme/speakaboo_theme.dart';
import '../services/api_service.dart';
import 'pass_paywall.dart';

/// A short, kind sentence for [error]. The original error is logged with [debugPrint].
String friendlyMessage(Object error, {String? context}) {
  debugPrint('[error${context == null ? '' : ' $context'}] $error');
  if (error is ApiException) {
    final status = error.statusCode;
    if (status == 429) return error.message; // the server already wrote a plain limit message
    if (status == 401 || status == 403) return 'Please restart the app and try again.';
    if (status == 503) return 'This feature is busy right now. Please try again in a minute.';
    if (status >= 500) return 'Something went wrong on our side. Please try again.';
    if (error.message.isNotEmpty && error.message.length < 140) return error.message;
    return 'That did not work. Please try again.';
  }
  if (error is SocketException || error is TimeoutException) {
    return 'No connection. Check your internet and try again.';
  }
  return 'Something went wrong. Please try again.';
}

class FriendlyError extends StatelessWidget {
  final Object error;
  final VoidCallback? onRetry;
  final String? context;

  const FriendlyError({super.key, required this.error, this.onRetry, this.context});

  @override
  Widget build(BuildContext buildContext) {
    final colors = buildContext.colors;
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(Icons.cloud_off_rounded, size: 40, color: colors.textSecondary),
            const SizedBox(height: 12),
            Text(
              friendlyMessage(error, context: context),
              textAlign: TextAlign.center,
              style: TextStyle(color: colors.textPrimary, fontSize: 15, height: 1.4),
            ),
            if (onRetry != null) ...[
              const SizedBox(height: 16),
              FilledButton(onPressed: onRetry, child: const Text('Try again')),
            ],
          ],
        ),
      ),
    );
  }
}

/// Shows [error] to the learner: the pass paywall for a daily-limit (429) error, a plain snackbar otherwise.
void showApiError(BuildContext buildContext, Object error, {String? context}) {
  final message = friendlyMessage(error, context: context);
  if (error is ApiException && error.statusCode == 429) {
    showPassPaywall(buildContext, reason: message);
    return;
  }
  ScaffoldMessenger.of(buildContext).showSnackBar(SnackBar(content: Text(message)));
}
