from django.core.management.base import BaseCommand
from core.models import Conversation, Message
from django.db.models import Count


class Command(BaseCommand):
    help = 'Merge duplicate conversations between the same users'

    def handle(self, *args, **options):
        from core.material_models import MaterialRequest
        
        # Get all conversations
        all_conversations = Conversation.objects.all().prefetch_related('participants')
        
        # Group conversations by participant pairs
        user_pair_convs = {}
        
        for conv in all_conversations:
            participants = list(conv.participants.all())
            if len(participants) == 2:
                # Create a unique key for this user pair (sorted to avoid duplicates)
                user_pair = tuple(sorted([p.id for p in participants]))
                
                if user_pair not in user_pair_convs:
                    user_pair_convs[user_pair] = []
                user_pair_convs[user_pair].append(conv)
        
        # Find and merge duplicates
        merged_count = 0
        deleted_count = 0
        
        for user_pair, conversations in user_pair_convs.items():
            if len(conversations) > 1:
                # Sort by updated_at to keep the most recent one
                conversations.sort(key=lambda c: c.updated_at, reverse=True)
                
                # Keep the first (most recent) conversation
                keep_conv = conversations[0]
                
                # Check if any of the conversations to delete are material request chats
                material_request_conv_ids = set(MaterialRequest.objects.filter(
                    conversation__isnull=False
                ).values_list('conversation_id', flat=True))
                
                self.stdout.write(
                    self.style.WARNING(
                        f'\nFound {len(conversations)} conversations for users {user_pair}'
                    )
                )
                
                # Merge messages from other conversations into the kept one
                for conv in conversations[1:]:
                    # Skip if this is an active material request chat
                    if conv.id in material_request_conv_ids:
                        self.stdout.write(
                            self.style.WARNING(
                                f'  Skipping Conv {conv.id} - Active material request chat'
                            )
                        )
                        continue
                    
                    # Move all messages to the kept conversation
                    messages = Message.objects.filter(conversation=conv)
                    message_count = messages.count()
                    
                    if message_count > 0:
                        messages.update(conversation=keep_conv)
                        self.stdout.write(
                            f'  Moved {message_count} messages from Conv {conv.id} to Conv {keep_conv.id}'
                        )
                    
                    # Delete the duplicate conversation
                    conv.delete()
                    deleted_count += 1
                    self.stdout.write(
                        self.style.SUCCESS(f'  Deleted Conv {conv.id}')
                    )
                
                merged_count += 1
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\n✓ Merged {merged_count} duplicate conversation pairs'
            )
        )
        self.stdout.write(
            self.style.SUCCESS(f'✓ Deleted {deleted_count} duplicate conversations')
        )
