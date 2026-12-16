import 'package:flutter_test/flutter_test.dart';
import 'package:gnresearch/models/atrey_agent.dart';
import 'package:gnresearch/models/session_log.dart';
import 'package:gnresearch/models/task_model.dart';
import 'package:gnresearch/services/qlinker_service.dart';
import 'package:gnresearch/services/rag_index_service.dart';
import 'package:gnresearch/services/workspace_mirror_service.dart';

void main() {
  test('WorkspaceMirrorService scans real gnresearch folders & .gnresearch.json manifests', () async {
    final projects = await WorkspaceMirrorService.instance.rescan();
    expect(projects.isNotEmpty, true);

    final tvCasty = projects.where((p) => p.folderName == 'tv casty').firstOrNull;
    expect(tvCasty, isNotNull);
    expect(tvCasty!.hasManifest, true);
    expect(tvCasty.displayName, 'TV Casty');
    expect(tvCasty.launchCmd, './launch_tv_casty.sh');

    final eyeC = projects.where((p) => p.folderName == 'eyeC').firstOrNull;
    expect(eyeC, isNotNull);
    expect(eyeC!.hasManifest, true);
  });

  test('RagIndexService BM25 ranks TV Casty top for Miracast/Samsung query', () async {
    final projects = await WorkspaceMirrorService.instance.rescan();
    RagIndexService.instance.rebuildFromProjects(projects);
    expect(RagIndexService.instance.chunkCount.value, greaterThan(20));

    final hits = RagIndexService.instance.retrieve(
      query: 'How does TV Casty Samsung VAAPI Miracast work?',
      topK: 5,
    );
    expect(hits.isNotEmpty, true);
    expect(hits.first.$1.projectFolder, 'tv casty');
  });

  test('QLinkerService performs 0ms offline search & missing-manifest audit', () async {
    await WorkspaceMirrorService.instance.rescan();
    final bot = QLinkerService();

    final (_, searchReply) = await bot.handleInput('tv cast');
    expect(searchReply.cards.any((c) => c.project.folderName == 'tv casty'), true);

    final (_, unindexedReply) = await bot.handleInput('cmd:unindexed');
    expect(unindexedReply.text.isNotEmpty, true);
  });

  test('Legacy Atrey & Task models stay backward compatible', () {
    final card = AtreyCard(
      id: 'c1',
      goalNumber: 1,
      tag: 'SYNTHESIS',
      headline: 'Test headline',
      summary: 'Summary text',
      detailedContent: 'Detailed content',
      deepDivePrompts: ['Prompt 1'],
    );
    final restored = AtreyCard.fromMap(card.toMap());
    expect(restored.headline, 'Test headline');

    final log = SessionLog(
      id: 'l1',
      taskId: 't1',
      timestamp: DateTime.now(),
      message: 'Sprint milestone 1',
    );
    expect(log.message, 'Sprint milestone 1');

    final task = TaskModel(
      id: 't1',
      title: 'Legacy compatibility check',
      status: TaskStatus.inProgress,
      priority: 'high',
      createdAt: DateTime.now(),
      updatedAt: DateTime.now(),
    );
    expect(task.title, 'Legacy compatibility check');
  });
}
