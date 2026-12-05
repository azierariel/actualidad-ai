import pytest
from actualidad import core

def test_demo_valid():
    core.validate(core.read_json('examples/demo.json'))
def test_source_must_exist():
    d=core.read_json('examples/demo.json'); d['beats'][0]['sources']=['fake']
    with pytest.raises(ValueError): core.validate(d)
def test_two_sources_required():
    d=core.read_json('examples/demo.json'); d['sources']=d['sources'][:1]
    with pytest.raises(ValueError): core.validate(d)
def test_unauthorized_clip():
    with pytest.raises(ValueError): core.check_clips([{'id':'x','file':'fake.mp4','rights':'unknown'}])
def test_caption_chunks():
    assert core.chunks('uno dos tres cuatro cinco',2)==['uno dos','tres cuatro','cinco']
