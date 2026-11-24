"""schema initiala

Revision ID: 0001
Revises: 
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0001'
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table('institutii',
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('cheie', sa.Text(), nullable=False),
    sa.Column('denumire', sa.Text(), nullable=False),
    sa.Column('raion', sa.Text(), nullable=False),
    sa.Column('localitate', sa.Text(), nullable=False),
    sa.Column('localitate_cheie', sa.Text(), nullable=False),
    sa.Column('tip', sa.Text(), nullable=True),
    sa.Column('profiluri', postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False),
    sa.Column('limbi', postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False),
    sa.Column('creat_la', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('actualizat_la', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_institutii'))
    )
    op.create_table('utilizatori',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('email', sa.Text(), nullable=False),
    sa.Column('nume', sa.Text(), nullable=False),
    sa.Column('parola_hash', sa.Text(), nullable=False),
    sa.Column('rol', sa.Enum('operator', 'administrator', name='rol', native_enum=False, length=16), nullable=False),
    sa.Column('activ', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('esecuri_autentificare', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('blocat_pana_la', sa.DateTime(timezone=True), nullable=True),
    sa.Column('creat_la', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_utilizatori'))
    )
    op.create_table('documente',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('nume_fisier', sa.Text(), nullable=False),
    sa.Column('sha256', sa.LargeBinary(), nullable=False),
    sa.Column('dimensiune', sa.BigInteger(), nullable=False),
    sa.Column('cale_stocare', sa.Text(), nullable=False),
    sa.Column('url_sursa', sa.Text(), nullable=False),
    sa.Column('descarcat_la', sa.Date(), nullable=False),
    sa.Column('incarcat_de', sa.Uuid(), nullable=False),
    sa.Column('incarcat_la', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['incarcat_de'], ['utilizatori.id'], name=op.f('fk_documente_incarcat_de_utilizatori')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_documente'))
    )
    op.create_table('jurnal_audit',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('utilizator_id', sa.Uuid(), nullable=True),
    sa.Column('actiune', sa.Text(), nullable=False),
    sa.Column('entitate', sa.Text(), nullable=False),
    sa.Column('entitate_id', sa.Text(), nullable=True),
    sa.Column('detalii', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'"), nullable=False),
    sa.Column('creat_la', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['utilizator_id'], ['utilizatori.id'], name=op.f('fk_jurnal_audit_utilizator_id_utilizatori')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_jurnal_audit'))
    )
    op.create_index(op.f('ix_jurnal_audit_creat_la'), 'jurnal_audit', ['creat_la'], unique=False)
    op.create_table('publicari',
    sa.Column('versiune', sa.Integer(), sa.Identity(always=False), nullable=False),
    sa.Column('creat_de', sa.Uuid(), nullable=False),
    sa.Column('creat_la', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('sha256_snapshot', sa.LargeBinary(), nullable=False),
    sa.Column('nota', sa.Text(), nullable=True),
    sa.Column('retrasa', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.ForeignKeyConstraint(['creat_de'], ['utilizatori.id'], name=op.f('fk_publicari_creat_de_utilizatori')),
    sa.PrimaryKeyConstraint('versiune', name=op.f('pk_publicari'))
    )
    op.create_table('sesiuni_autentificare',
    sa.Column('token_hash', sa.LargeBinary(), nullable=False),
    sa.Column('utilizator_id', sa.Uuid(), nullable=False),
    sa.Column('creat_la', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('expira_la', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['utilizator_id'], ['utilizatori.id'], name=op.f('fk_sesiuni_autentificare_utilizator_id_utilizatori'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('token_hash', name=op.f('pk_sesiuni_autentificare'))
    )
    op.create_index(op.f('ix_sesiuni_autentificare_expira_la'), 'sesiuni_autentificare', ['expira_la'], unique=False)
    op.create_index(op.f('ix_sesiuni_autentificare_utilizator_id'), 'sesiuni_autentificare', ['utilizator_id'], unique=False)
    op.create_table('importuri',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('document_id', sa.Uuid(), nullable=False),
    sa.Column('sesiune_an', sa.Integer(), nullable=False),
    sa.Column('stare', sa.Enum('incarcat', 'extragere', 'eroare', 'revizuire', 'pregatit', 'publicat', 'inlocuit', 'retras', 'anulat', name='stare_import', native_enum=False, length=16), nullable=False),
    sa.Column('mesaj_eroare', sa.Text(), nullable=True),
    sa.Column('creat_de', sa.Uuid(), nullable=False),
    sa.Column('creat_la', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('actualizat_la', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['creat_de'], ['utilizatori.id'], name=op.f('fk_importuri_creat_de_utilizatori')),
    sa.ForeignKeyConstraint(['document_id'], ['documente.id'], name=op.f('fk_importuri_document_id_documente')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_importuri'))
    )
    op.create_index(op.f('ix_importuri_document_id'), 'importuri', ['document_id'], unique=False)
    op.create_table('aliasuri',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('institutie_id', sa.Text(), nullable=False),
    sa.Column('text_brut', sa.Text(), nullable=False),
    sa.Column('import_id', sa.Uuid(), nullable=True),
    sa.Column('creat_la', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['import_id'], ['importuri.id'], name=op.f('fk_aliasuri_import_id_importuri')),
    sa.ForeignKeyConstraint(['institutie_id'], ['institutii.id'], name=op.f('fk_aliasuri_institutie_id_institutii')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_aliasuri'))
    )
    op.create_table('randuri_import',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('import_id', sa.Uuid(), nullable=False),
    sa.Column('pagina', sa.Integer(), nullable=False),
    sa.Column('pozitie', sa.Integer(), nullable=False),
    sa.Column('raion', sa.Text(), nullable=False),
    sa.Column('localitate', sa.Text(), nullable=False),
    sa.Column('denumire_bruta', sa.Text(), nullable=False),
    sa.Column('cheie', sa.Text(), nullable=False),
    sa.Column('candidati', sa.Numeric(precision=10, scale=2), nullable=True),
    sa.Column('promovati', sa.Numeric(precision=10, scale=2), nullable=True),
    sa.Column('respinsi', sa.Numeric(precision=10, scale=2), nullable=True),
    sa.Column('rata_promovare', sa.Numeric(precision=10, scale=2), nullable=True),
    sa.Column('media_examen', sa.Numeric(precision=10, scale=2), nullable=True),
    sa.Column('media_liceu', sa.Numeric(precision=10, scale=2), nullable=True),
    sa.Column('diferenta', sa.Numeric(precision=10, scale=2), nullable=True),
    sa.Column('probleme', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'"), nullable=False),
    sa.Column('propunere', sa.Enum('auto', 'revizuire', 'noua', name='propunere', native_enum=False, length=16), nullable=False),
    sa.Column('scor', sa.Float(), nullable=True),
    sa.Column('motiv_potrivire', sa.Text(), nullable=True),
    sa.Column('sugestii', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'"), nullable=False),
    sa.Column('decizie', sa.Enum('existenta', 'noua', 'exclus', name='decizie_rand', native_enum=False, length=16), nullable=True),
    sa.Column('institutie_id', sa.Text(), nullable=True),
    sa.Column('motiv_decizie', sa.Text(), nullable=True),
    sa.Column('decis_de', sa.Uuid(), nullable=True),
    sa.Column('decis_la', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['decis_de'], ['utilizatori.id'], name=op.f('fk_randuri_import_decis_de_utilizatori')),
    sa.ForeignKeyConstraint(['import_id'], ['importuri.id'], name=op.f('fk_randuri_import_import_id_importuri'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['institutie_id'], ['institutii.id'], name=op.f('fk_randuri_import_institutie_id_institutii')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_randuri_import'))
    )
    op.create_index(op.f('ix_randuri_import_institutie_id'), 'randuri_import', ['institutie_id'], unique=False)
    op.create_table('corectii',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('rand_id', sa.BigInteger(), nullable=False),
    sa.Column('camp', sa.Text(), nullable=False),
    sa.Column('valoare_originala', sa.Numeric(precision=10, scale=2), nullable=True),
    sa.Column('valoare_noua', sa.Numeric(precision=10, scale=2), nullable=False),
    sa.Column('motiv', sa.Text(), nullable=False),
    sa.Column('autor', sa.Uuid(), nullable=False),
    sa.Column('creat_la', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['autor'], ['utilizatori.id'], name=op.f('fk_corectii_autor_utilizatori')),
    sa.ForeignKeyConstraint(['rand_id'], ['randuri_import.id'], name=op.f('fk_corectii_rand_id_randuri_import'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_corectii'))
    )
    op.create_index(op.f('ix_corectii_rand_id'), 'corectii', ['rand_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_corectii_rand_id'), table_name='corectii')
    op.drop_table('corectii')
    op.drop_index(op.f('ix_randuri_import_institutie_id'), table_name='randuri_import')
    op.drop_table('randuri_import')
    op.drop_table('aliasuri')
    op.drop_index(op.f('ix_importuri_document_id'), table_name='importuri')
    op.drop_table('importuri')
    op.drop_index(op.f('ix_sesiuni_autentificare_utilizator_id'), table_name='sesiuni_autentificare')
    op.drop_index(op.f('ix_sesiuni_autentificare_expira_la'), table_name='sesiuni_autentificare')
    op.drop_table('sesiuni_autentificare')
    op.drop_table('publicari')
    op.drop_index(op.f('ix_jurnal_audit_creat_la'), table_name='jurnal_audit')
    op.drop_table('jurnal_audit')
    op.drop_table('documente')
    op.drop_table('utilizatori')
    op.drop_table('institutii')
