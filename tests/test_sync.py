import unittest
from scripts import sync_youtube as sync

class SyncTests(unittest.TestCase):
    def test_api_pagination_follows_every_page(self):
        original=sync.api
        def fake(key,resource,**params):
            if params.get('pageToken')=='next':return {'items':[{'id':'two'}]}
            return {'items':[{'id':'one'}],'nextPageToken':'next'}
        sync.api=fake
        try:self.assertEqual([x['id'] for x in sync.pages('secret','videos','items',part='snippet')],['one','two'])
        finally:sync.api=original

    def test_incremental_updates_public_recent_and_preserves_unseen(self):
        original=sync.api
        def fake(key,resource,**params):
            if resource=='channels':return {'items':[{'id':'UCtest','snippet':{'title':'Test'},'contentDetails':{'relatedPlaylists':{'uploads':'UUtest'}}}]}
            if resource=='playlistItems':return {'items':[{'contentDetails':{'videoId':'public1'}},{'contentDetails':{'videoId':'private1'}}]}
            if resource=='videos':return {'items':[{'id':'public1','snippet':{'title':'Verified title','publishedAt':'2026-01-01','thumbnails':{}},'contentDetails':{'duration':'PT75S'},'status':{'privacyStatus':'public','embeddable':True}},{'id':'private1','snippet':{'title':'Private'},'contentDetails':{'duration':'PT30S'},'status':{'privacyStatus':'private'}}]}
            raise AssertionError(resource)
        sync.api=fake
        old={'channel':{'channelId':'UCtest','verified':True},'sync':{'catalogComplete':True},'playlists':[],'videos':[{'id':'older','title':'Preserve me'},{'id':'private1','title':'No longer public'}]}
        try:
            result=sync.api_incremental('secret',old)
            by_id={v['id']:v for v in result['videos']}
            self.assertEqual(result['sync']['mode'],'api-incremental')
            self.assertTrue(result['sync']['catalogComplete'])
            self.assertEqual(by_id['public1']['title'],'Verified title')
            self.assertEqual(by_id['older']['title'],'Preserve me')
            self.assertNotIn('private1',by_id)
        finally:sync.api=original

    def test_duration_parser(self):
        self.assertEqual(sync.iso_duration('PT1H2M3S'),3723)
        self.assertEqual(sync.iso_duration('PT75S'),75)

    def test_dotenv_loading_preserves_process_environment(self):
        import os, tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as directory:
            path=sync.Path(directory)/'.env'
            path.write_text('YOUTUBE_API_KEY=file-placeholder\nOTHER=value # comment\n',encoding='utf-8')
            with patch.dict(os.environ,{'YOUTUBE_API_KEY':'process-placeholder'},clear=False):
                sync.load_dotenv(path)
                self.assertEqual(os.environ['YOUTUBE_API_KEY'],'process-placeholder')
                self.assertEqual(os.environ['OTHER'],'value')
                os.environ.pop('OTHER',None)

if __name__=='__main__':unittest.main(verbosity=2)
