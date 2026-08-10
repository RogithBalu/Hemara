import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../models/chat_message.dart';
import '../providers/chat_provider.dart';
import '../theme/app_colors.dart';
import '../theme/app_typography.dart';
import '../widgets/recommendation_card_widget.dart';

class ChatView extends StatefulWidget {
  final String? presetMessage;

  const ChatView({super.key, this.presetMessage});

  @override
  State<ChatView> createState() => ChatViewState();
}

class ChatViewState extends State<ChatView> {
  final TextEditingController _textController = TextEditingController();
  final ScrollController _scrollController = ScrollController();

  @override
  void initState() {
    super.initState();
    if (widget.presetMessage != null) {
      WidgetsBinding.instance.addPostFrameCallback((_) => sendPresetMessage(widget.presetMessage!));
    }
  }

  /// Called by the shell when the user triggers a "full plan"/"compare
  /// funds"-style quick action from Dashboard while already on this tab.
  void sendPresetMessage(String text) {
    _textController.text = text;
    _handleSend();
  }

  void _handleSend() {
    final text = _textController.text.trim();
    if (text.isEmpty) return;

    _textController.clear();
    Provider.of<ChatProvider>(context, listen: false).sendMessage(text);
    _scrollToBottom();
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollController.hasClients) {
        _scrollController.animateTo(
          _scrollController.position.maxScrollExtent,
          duration: const Duration(milliseconds: 300),
          curve: Curves.easeOut,
        );
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final chatProvider = Provider.of<ChatProvider>(context);
    final messages = chatProvider.messages;

    return Scaffold(
      appBar: AppBar(
        title: const Text("Hemara Agent Chat"),
        actions: [
          IconButton(
            icon: const Icon(Icons.info_outline),
            onPressed: () {
              showAboutDialog(
                context: context,
                applicationName: "Hemara Financial Intelligence",
                applicationVersion: "1.0.0",
                children: [
                  Text(ChatProvider.standingDisclaimer, style: AppTypography.disclaimer),
                ],
              );
            },
          ),
        ],
      ),
      body: Column(
        children: [
          Container(
            width: double.infinity,
            color: AppColors.tealTint,
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
            child: Text(
              "Informational only — not personalized financial advice.",
              style: AppTypography.disclaimer,
            ),
          ),
          Expanded(
            child: ListView.builder(
              controller: _scrollController,
              padding: const EdgeInsets.all(16.0),
              itemCount: messages.length + (chatProvider.isProcessing ? 1 : 0),
              itemBuilder: (context, index) {
                if (index >= messages.length) {
                  return _buildTypingIndicator();
                }
                final message = messages[index];
                return _buildMessageItem(context, message, chatProvider);
              },
            ),
          ),
          Container(
            height: 44,
            padding: const EdgeInsets.symmetric(horizontal: 12),
            child: ListView(
              scrollDirection: Axis.horizontal,
              children: [
                _buildQuickChip("Give me a full plan"),
                const SizedBox(width: 8),
                _buildQuickChip("What is my SIP budget?"),
                const SizedBox(width: 8),
                _buildQuickChip("Compare mutual funds"),
                const SizedBox(width: 8),
                _buildQuickChip("Estimate insurance gap"),
              ],
            ),
          ),
          const SizedBox(height: 6),
          Container(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 16),
            color: AppColors.surfaceContainerLowest,
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _textController,
                    decoration: const InputDecoration(hintText: "Ask Hemara agents..."),
                    onSubmitted: (_) => _handleSend(),
                  ),
                ),
                const SizedBox(width: 8),
                IconButton(
                  icon: const Icon(Icons.send_rounded),
                  color: AppColors.accentTealButton,
                  onPressed: _handleSend,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildTypingIndicator() {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12.0),
      child: Row(
        children: [
          const CircleAvatar(
            radius: 14,
            backgroundColor: AppColors.primaryContainerNavy,
            child: Icon(Icons.smart_toy_outlined, size: 16, color: Colors.white),
          ),
          const SizedBox(width: 8),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
            decoration: BoxDecoration(
              color: AppColors.surfaceContainerLow,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: AppColors.hairlineBorder),
            ),
            child: const SizedBox(
              width: 14,
              height: 14,
              child: CircularProgressIndicator(strokeWidth: 2),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildQuickChip(String label) {
    return ActionChip(
      label: Text(label, style: AppTypography.bodySmall),
      backgroundColor: AppColors.navyTint,
      onPressed: () {
        _textController.text = label;
        _handleSend();
      },
    );
  }

  Widget _buildMessageItem(BuildContext context, ChatMessage message, ChatProvider provider) {
    final isUser = message.sender == MessageSender.user;

    return Padding(
      padding: const EdgeInsets.only(bottom: 12.0),
      child: Row(
        mainAxisAlignment: isUser ? MainAxisAlignment.end : MainAxisAlignment.start,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (!isUser) ...[
            const CircleAvatar(
              radius: 14,
              backgroundColor: AppColors.primaryContainerNavy,
              child: Icon(Icons.smart_toy_outlined, size: 16, color: Colors.white),
            ),
            const SizedBox(width: 8),
          ],
          Flexible(
            child: Column(
              crossAxisAlignment: isUser ? CrossAxisAlignment.end : CrossAxisAlignment.start,
              children: [
                Text(
                  isUser ? "You" : "Hemara",
                  style: AppTypography.labelMedium.copyWith(fontSize: 11),
                ),
                const SizedBox(height: 4),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                  decoration: BoxDecoration(
                    color: isUser ? AppColors.primaryNavy : AppColors.surfaceContainerLow,
                    borderRadius: BorderRadius.only(
                      topLeft: const Radius.circular(12),
                      topRight: const Radius.circular(12),
                      bottomLeft: Radius.circular(isUser ? 12 : 2),
                      bottomRight: Radius.circular(isUser ? 2 : 12),
                    ),
                    border: isUser ? null : Border.all(color: AppColors.hairlineBorder, width: 1.0),
                  ),
                  child: Text(
                    message.text,
                    style: AppTypography.bodyMedium.copyWith(
                      color: isUser ? Colors.white : AppColors.onSurface,
                    ),
                  ),
                ),
                if (message.recommendation != null)
                  RecommendationCardWidget(
                    message: message,
                    onConfirm: () => provider.confirmRecommendation(message.id),
                    onDecline: () => provider.declineRecommendation(message.id),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
