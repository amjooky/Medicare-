"""
Generate a visual database schema diagram using graphviz
Run: python generate_db_diagram.py
Output: database_schema.png
"""

try:
    from graphviz import Digraph
except ImportError:
    print("Please install graphviz: pip install graphviz")
    print("Also install system graphviz: https://graphviz.org/download/")
    exit(1)

def create_database_diagram():
    """Create a visual database schema diagram"""
    
    # Create graph
    dot = Digraph(comment='VoiceCare Database Schema')
    dot.attr(rankdir='TB', splines='ortho', nodesep='0.8', ranksep='1.2')
    dot.attr('node', shape='record', style='filled', fillcolor='lightblue', 
             fontname='Arial', fontsize='10')
    dot.attr('edge', fontname='Arial', fontsize='9', color='#666666')
    
    # Define tables with their key fields
    tables = {
        'users': [
            'id (UUID) PK',
            'email UK',
            'password_hash',
            'role (enum)',
            'status (enum)',
            'first_name',
            'last_name',
            'phone',
            'timezone',
            'settings (JSON)',
            'created_at',
            'updated_at'
        ],
        'relationships': [
            'id (UUID) PK',
            'elder_id FK',
            'caregiver_id FK',
            'caregiver_role (enum)',
            'status (enum)',
            'invite_code UK',
            'invited_by FK',
            'invited_at',
            'accepted_at',
            'revoked_at',
            'created_at'
        ],
        'prescriptions': [
            'id (UUID) PK',
            'doctor_id FK',
            'elder_id FK',
            'medicine_name',
            'dosage',
            'instructions',
            'start_date',
            'end_date',
            'frequency_type (enum)',
            'frequency_config (JSON)',
            'voice_message_url',
            'status (enum)',
            'created_at'
        ],
        'alarms': [
            'id (UUID) PK',
            'elder_id FK',
            'creator_id FK',
            'creator_role (enum)',
            'prescription_id FK',
            'label',
            'description',
            'time',
            'recurrence_rule (JSON)',
            'voice_message_url',
            'acknowledgment_window',
            'status (enum)',
            'created_at'
        ],
        'alarm_instances': [
            'id (UUID) PK',
            'alarm_id FK',
            'elder_id FK',
            'scheduled_at',
            'triggered_at',
            'acknowledged_at',
            'missed_at',
            'snoozed_until',
            'skipped_at',
            'skipped_by FK',
            'status (enum)',
            'acknowledgment_delay',
            'created_at'
        ],
        'voice_messages': [
            'id (UUID) PK',
            'uploader_id FK',
            'file_name',
            'file_path',
            'file_size_bytes',
            'mime_type',
            'duration_seconds',
            'used_by_prescriptions',
            'used_by_alarms',
            'status (enum)',
            'uploaded_at'
        ],
        'audit_logs': [
            'id (UUID) PK',
            'user_id FK',
            'action (enum)',
            'entity_type',
            'entity_id',
            'changes (JSONB)',
            'ip_address',
            'user_agent',
            'timestamp'
        ],
        'refresh_tokens': [
            'id (UUID) PK',
            'user_id FK',
            'token_hash UK',
            'expires_at',
            'revoked',
            'created_at',
            'last_used_at'
        ]
    }
    
    # Add table nodes
    for table_name, fields in tables.items():
        label = '{' + table_name.upper() + '|' + '\\l'.join(fields) + '\\l}'
        color = {
            'users': '#FFE6E6',
            'relationships': '#E6F3FF',
            'prescriptions': '#E6FFE6',
            'alarms': '#FFF3E6',
            'alarm_instances': '#FFE6F3',
            'voice_messages': '#F3E6FF',
            'audit_logs': '#E6E6E6',
            'refresh_tokens': '#FFFDE6'
        }.get(table_name, 'lightblue')
        
        dot.node(table_name, label=label, fillcolor=color)
    
    # Define relationships with labels
    relationships = [
        # Users relationships
        ('users', 'relationships', 'elder_id\n(elder)'),
        ('users', 'relationships', 'caregiver_id\n(caregiver)'),
        ('users', 'prescriptions', 'doctor_id\n(prescribes)'),
        ('users', 'prescriptions', 'elder_id\n(receives)'),
        ('users', 'alarms', 'elder_id\n(receives alarms)'),
        ('users', 'alarms', 'creator_id\n(creates)'),
        ('users', 'alarm_instances', 'elder_id\n(has instances)'),
        ('users', 'voice_messages', 'uploader_id\n(uploads)'),
        ('users', 'audit_logs', 'user_id\n(actions)'),
        ('users', 'refresh_tokens', 'user_id\n(tokens)'),
        
        # Prescription to Alarms
        ('prescriptions', 'alarms', 'prescription_id\n(generates)'),
        
        # Alarms to Instances
        ('alarms', 'alarm_instances', 'alarm_id\n(creates instances)'),
        
        # Relationships references
        ('users', 'relationships', 'invited_by'),
        ('users', 'relationships', 'revoked_by'),
        
        # Alarm instances skipped by
        ('users', 'alarm_instances', 'skipped_by'),
    ]
    
    # Add edges
    for source, target, label in relationships:
        dot.edge(source, target, label=label, arrowhead='crow')
    
    return dot

def main():
    """Generate and save the diagram"""
    print("Generating VoiceCare Database Schema Diagram...")
    
    try:
        diagram = create_database_diagram()
        
        # Save as PNG
        output_file = 'database_schema'
        diagram.render(output_file, format='png', cleanup=True)
        print(f"✓ Diagram saved as {output_file}.png")
        
        # Also save as SVG for scalability
        diagram.render(output_file + '_svg', format='svg', cleanup=True)
        print(f"✓ Diagram saved as {output_file}_svg.svg")
        
        # Save source DOT file
        with open(output_file + '.dot', 'w') as f:
            f.write(diagram.source)
        print(f"✓ Source saved as {output_file}.dot")
        
        print("\n" + "="*60)
        print("DATABASE SCHEMA SUMMARY")
        print("="*60)
        print("\n8 Core Tables:")
        print("  1. USERS - Authentication and user profiles")
        print("  2. RELATIONSHIPS - Elder-Caregiver connections")
        print("  3. PRESCRIPTIONS - Medical prescriptions")
        print("  4. ALARMS - Scheduled reminders")
        print("  5. ALARM_INSTANCES - Individual alarm occurrences")
        print("  6. VOICE_MESSAGES - Audio file management")
        print("  7. AUDIT_LOGS - Complete audit trail")
        print("  8. REFRESH_TOKENS - JWT token management")
        print("\nKey Features:")
        print("  • Multi-role system (Doctor, Elder, Tutor, Admin)")
        print("  • Invitation-based relationship system")
        print("  • Flexible prescription scheduling")
        print("  • Comprehensive alarm tracking")
        print("  • Voice message integration")
        print("  • Complete audit trail")
        print("  • Secure token management")
        print("\nDatabase Type: PostgreSQL/SQLite")
        print("ORM: SQLAlchemy")
        print("Migrations: Alembic")
        print("="*60)
        
    except Exception as e:
        print(f"Error generating diagram: {e}")
        print("\nMake sure you have:")
        print("1. Installed graphviz Python package: pip install graphviz")
        print("2. Installed system graphviz: https://graphviz.org/download/")

if __name__ == '__main__':
    main()
