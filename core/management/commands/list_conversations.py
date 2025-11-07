from django.core.management.base import BaseCommand
from core.models import Conversation
from core.material_models import MaterialRequest


class Command(BaseCommand):
    help = 'List all conversations and their types'

    def handle(self, *args, **options):
        # Get all conversations
        all_conversations = Conversation.objects.all().prefetch_related('participants')
        
        self.stdout.write(f"\nTotal conversations: {all_conversations.count()}\n")
        
        # Check which ones are material request chats
        material_request_convs = MaterialRequest.objects.filter(
            conversation__isnull=False
        ).select_related('conversation').prefetch_related('conversation__participants')
        
        material_conv_ids = set(mr.conversation.id for mr in material_request_convs)
        
        self.stdout.write(self.style.WARNING("\n=== MATERIAL REQUEST CHATS ==="))
        for mr in material_request_convs:
            participants = list(mr.conversation.participants.all())
            self.stdout.write(
                f"Conv ID: {mr.conversation.id} | "
                f"Participants: {', '.join([p.username for p in participants])} | "
                f"Status: {mr.status} | "
                f"Chat Active: {mr.chat_active}"
            )
        
        self.stdout.write(self.style.SUCCESS("\n=== REGULAR MUTUAL-FOLLOWING CHATS ==="))
        regular_convs = all_conversations.exclude(id__in=material_conv_ids)
        for conv in regular_convs:
            participants = list(conv.participants.all())
            self.stdout.write(
                f"Conv ID: {conv.id} | "
                f"Participants: {', '.join([p.username for p in participants])}"
            )
        
        self.stdout.write(f"\nMaterial request chats: {len(material_conv_ids)}")
        self.stdout.write(f"Regular chats: {regular_convs.count()}\n")
