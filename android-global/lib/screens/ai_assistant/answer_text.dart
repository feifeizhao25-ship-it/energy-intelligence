import 'package:flutter/material.dart';

class AnswerPiece {
  const AnswerPiece(this.text, {this.bold = false});
  final String text;
  final bool bold;
}

/// Headings, bold, and inline formulas become readable text. Formulas stay in words.
List<AnswerPiece> answerPieces(String raw) {
  final cleaned = raw.split('\n').map((line) {
    var next = line.replaceFirst(RegExp(r'^\s*#{1,6}\s*'), '');
    next = next.replaceAllMapped(RegExp(r'\$([^$]+)\$'), (m) => 'Formula: ${m[1]!.trim()}');
    next = next.replaceAll('`', '');
    next = next.replaceFirst(RegExp(r'^\s*[-*]\s+'), '• ');
    return next;
  }).join('\n').replaceAll(RegExp(r'\n{3,}'), '\n\n').trim();

  final pieces = <AnswerPiece>[];
  final marks = RegExp(r'\*\*(.+?)\*\*');
  var start = 0;
  for (final match in marks.allMatches(cleaned)) {
    if (match.start > start) pieces.add(AnswerPiece(cleaned.substring(start, match.start)));
    pieces.add(AnswerPiece(match.group(1)!, bold: true));
    start = match.end;
  }
  if (start < cleaned.length) pieces.add(AnswerPiece(cleaned.substring(start)));
  return [for (final piece in pieces) if (piece.text.isNotEmpty) piece];
}

Widget answerRichText(String raw) {
  return Text.rich(
    TextSpan(children: [
      for (final piece in answerPieces(raw))
        TextSpan(
          text: piece.text,
          style: piece.bold ? const TextStyle(fontWeight: FontWeight.w700) : null,
        ),
    ]),
    style: const TextStyle(fontSize: 14, height: 1.55),
  );
}
