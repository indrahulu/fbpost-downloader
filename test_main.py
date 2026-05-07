import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from main import (
    download_image,
    extract_images,
    extract_page_identifier,
    fetch_posts,
    get_image_extension,
    prompt_int,
)


class TestExtractPageIdentifier(unittest.TestCase):

    def test_url_https_www(self):
        self.assertEqual(
            extract_page_identifier('https://www.facebook.com/namahalaman'),
            'namahalaman',
        )

    def test_url_trailing_slash(self):
        self.assertEqual(
            extract_page_identifier('https://www.facebook.com/namahalaman/'),
            'namahalaman',
        )

    def test_url_without_www(self):
        self.assertEqual(
            extract_page_identifier('https://facebook.com/mypage'),
            'mypage',
        )

    def test_url_with_query_string(self):
        self.assertEqual(
            extract_page_identifier('https://www.facebook.com/mypage?ref=ts'),
            'mypage',
        )

    def test_plain_identifier_returned_as_is(self):
        self.assertEqual(extract_page_identifier('namahalaman'), 'namahalaman')

    def test_reserved_path_home(self):
        result = extract_page_identifier('https://www.facebook.com/home')
        self.assertEqual(result, 'https://www.facebook.com/home')

    def test_reserved_path_groups(self):
        result = extract_page_identifier('https://www.facebook.com/groups')
        self.assertEqual(result, 'https://www.facebook.com/groups')

    def test_whitespace_stripped(self):
        self.assertEqual(
            extract_page_identifier('  https://www.facebook.com/mypage  '),
            'mypage',
        )


class TestGetImageExtension(unittest.TestCase):

    def test_jpg(self):
        self.assertEqual(get_image_extension('https://example.com/photo.jpg'), '.jpg')

    def test_jpeg(self):
        self.assertEqual(get_image_extension('https://example.com/photo.jpeg'), '.jpeg')

    def test_png(self):
        self.assertEqual(get_image_extension('https://example.com/photo.png'), '.png')

    def test_gif(self):
        self.assertEqual(get_image_extension('https://example.com/anim.gif'), '.gif')

    def test_webp(self):
        self.assertEqual(get_image_extension('https://example.com/photo.webp'), '.webp')

    def test_unknown_extension_defaults_to_jpg(self):
        self.assertEqual(get_image_extension('https://example.com/photo.bmp'), '.jpg')

    def test_no_extension_defaults_to_jpg(self):
        self.assertEqual(get_image_extension('https://example.com/photo'), '.jpg')

    def test_query_string_ignored(self):
        self.assertEqual(
            get_image_extension('https://example.com/photo.png?size=large&v=2'),
            '.png',
        )

    def test_uppercase_matched_after_lower(self):
        self.assertEqual(get_image_extension('https://example.com/photo.PNG'), '.png')


class TestPromptInt(unittest.TestCase):

    @patch('builtins.input', return_value='5')
    def test_valid_input(self, _mock):
        self.assertEqual(prompt_int('msg: ', minimum=0), 5)

    @patch('builtins.input', side_effect=['abc', '3'])
    @patch('builtins.print')
    def test_invalid_then_valid(self, _print, _input):
        self.assertEqual(prompt_int('msg: ', minimum=0), 3)

    @patch('builtins.input', side_effect=['-1', '2'])
    @patch('builtins.print')
    def test_below_minimum_then_valid(self, _print, _input):
        self.assertEqual(prompt_int('msg: ', minimum=1), 2)

    @patch('builtins.input', return_value='0')
    def test_zero_with_minimum_zero(self, _mock):
        self.assertEqual(prompt_int('msg: ', minimum=0), 0)


class TestDownloadImage(unittest.TestCase):

    @patch('main.requests.get')
    def test_successful_download(self, mock_get):
        mock_response = MagicMock()
        mock_response.iter_content.return_value = [b'chunk1', b'chunk2']
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, 'image.jpg')
            result = download_image('https://example.com/image.jpg', filepath)

        self.assertTrue(result)

    @patch('main.requests.get')
    @patch('builtins.print')
    def test_failed_download_returns_false(self, _print, mock_get):
        mock_get.side_effect = Exception('Connection error')

        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, 'image.jpg')
            result = download_image('https://example.com/image.jpg', filepath)

        self.assertFalse(result)

    @patch('main.requests.get')
    def test_file_written_with_content(self, mock_get):
        mock_response = MagicMock()
        mock_response.iter_content.return_value = [b'hello', b'world']
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, 'image.jpg')
            download_image('https://example.com/image.jpg', filepath)
            with open(filepath, 'rb') as f:
                content = f.read()

        self.assertEqual(content, b'helloworld')


class TestExtractImages(unittest.TestCase):

    def test_single_photo_with_photo_image(self):
        post = {
            'media': [
                {'photo_image': {'uri': 'https://example.com/hi-res.jpg'}, 'thumbnail': 'https://example.com/thumb.jpg'}
            ]
        }
        self.assertEqual(extract_images(post), ['https://example.com/hi-res.jpg'])

    def test_falls_back_to_thumbnail_when_no_photo_image(self):
        post = {
            'media': [
                {'thumbnail': 'https://example.com/thumb.jpg'}
            ]
        }
        self.assertEqual(extract_images(post), ['https://example.com/thumb.jpg'])

    def test_multiple_photos(self):
        post = {
            'media': [
                {'photo_image': {'uri': 'https://example.com/1.jpg'}},
                {'photo_image': {'uri': 'https://example.com/2.jpg'}},
            ]
        }
        self.assertEqual(extract_images(post), [
            'https://example.com/1.jpg',
            'https://example.com/2.jpg',
        ])

    def test_no_media_field(self):
        self.assertEqual(extract_images({}), [])

    def test_empty_media_list(self):
        self.assertEqual(extract_images({'media': []}), [])

    def test_media_item_without_url_skipped(self):
        post = {
            'media': [
                {},  # tidak ada photo_image maupun thumbnail
                {'photo_image': {'uri': 'https://example.com/ok.jpg'}},
            ]
        }
        self.assertEqual(extract_images(post), ['https://example.com/ok.jpg'])


class TestFetchPosts(unittest.TestCase):

    @patch('main.ApifyClient')
    def test_returns_items_from_dataset(self, MockClient):
        items = [
            {'text': 'Post 1', 'time': '2025-01-01T10:00:00.000Z'},
            {'text': 'Post 2', 'time': '2025-01-02T10:00:00.000Z'},
        ]
        mock_client  = MockClient.return_value
        mock_run     = {'defaultDatasetId': 'dataset-123'}
        mock_actor   = mock_client.actor.return_value
        mock_actor.call.return_value = mock_run
        mock_dataset = mock_client.dataset.return_value
        mock_dataset.iterate_items.return_value = iter(items)

        result = fetch_posts('https://www.facebook.com/mypage', 'token123', 2)

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]['text'], 'Post 1')
        mock_actor.call.assert_called_once_with(run_input={
            'startUrls': [{'url': 'https://www.facebook.com/mypage'}],
            'resultsLimit': 2,
        })

    @patch('main.ApifyClient')
    def test_passes_correct_results_limit(self, MockClient):
        mock_client  = MockClient.return_value
        mock_actor   = mock_client.actor.return_value
        mock_actor.call.return_value = {'defaultDatasetId': 'ds'}
        mock_client.dataset.return_value.iterate_items.return_value = iter([])

        fetch_posts('https://www.facebook.com/page', 'tok', 7)

        call_args = mock_actor.call.call_args[1]['run_input']
        self.assertEqual(call_args['resultsLimit'], 7)


if __name__ == '__main__':
    unittest.main()

