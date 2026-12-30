from amendmenttrace.storage import init_db, add_document, get_document, list_documents, delete_document
def test_document_storage_roundtrip(tmp_path):
    db=tmp_path/"test.db"; init_db(db)
    did=add_document("a.pdf","agreement","application/pdf","abc",[{"page":1,"text":"test clause"}],{},db)
    assert get_document(did,db)["pages"][0]["text"]=="test clause"
    assert list_documents(db)[0]["filename"]=="a.pdf"
    assert delete_document(did,db) is True
