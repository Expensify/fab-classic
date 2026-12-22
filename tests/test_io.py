# -*- coding: utf-8 -*-
import sys
from io import BytesIO, StringIO

from nose.tools import eq_

from fabric.io import OutputLooper
from fabric.context_managers import hide, settings, show
from mock_streams import mock_streams


def test_request_prompts():
    """
    Test valid responses from prompts
    """
    def run(txt, prompts):
        with settings(prompts=prompts):
            # try to fulfil the OutputLooper interface, only want to test
            # _get_prompt_response. (str has a method upper)
            ol = OutputLooper(str, 'upper', None, list(txt), None)
            return ol._get_prompt_response()

    prompts = {"prompt2": "response2",
               "prompt1": "response1",
               "prompt": "response"
               }

    eq_(run("this is a prompt for prompt1", prompts), ("prompt1", "response1"))
    eq_(run("this is a prompt for prompt2", prompts), ("prompt2", "response2"))
    eq_(run("this is a prompt for promptx:", prompts), (None, None))
    eq_(run("prompt for promp", prompts), (None, None))


@mock_streams('stdout')
def test_pip_progressbar_at_4096_byte_boundary_error():
    """
    Test for unicode characters from the pip installation progress bar
    causing a UnicodeDecodeError.
    """
    expect = '█' * 4096

    class Mock(object):
        def __init__(self):
            three_bytes = u'█'.encode('utf-8')
            # 4096 comes from OutputLooper.read_size being hard-coded to 4096
            self.source = BytesIO(three_bytes * 4096)

        def get_unicode_bytes(self, size):
            return self.source.read(size)

    ol = OutputLooper(Mock(), 'get_unicode_bytes', sys.stdout, None, None)

    with settings(hide('everything')):
        ol.loop()
    eq_(expect, sys.stdout.getvalue())


@mock_streams('stdout')
def test_linewise_eof_empty_fragment_outputs_complete_line():
    class Mock(object):
        def __init__(self):
            self.responses = ['1\n', '']

        def recv(self, size):
            return self.responses.pop(0)

    with settings(host_string='host1', linewise=True):
        OutputLooper(Mock(), 'recv', sys.stdout, [], None).loop()

    eq_(sys.stdout.getvalue(), '[host1] out: 1\n[host1] out: \n')


def test_output_prefix_is_not_repeated_when_line_spans_reads():
    class Mock(object):
        def __init__(self):
            self.responses = [b'one', b' two\nthree', b'!\n\n', b'']

        def recv(self, size):
            return self.responses.pop(0)

    stream = StringIO()
    capture = []
    with settings(show('stdout'), host_string='host1', linewise=False, output_prefix=True):
        OutputLooper(Mock(), 'recv', stream, capture, None).loop()

    eq_(stream.getvalue(), '[host1] out: one two\n[host1] out: three!\n[host1] out: \n')
    eq_(''.join(capture), 'one two\nthree!\n\n')


def test_output_prefix_is_not_repeated_when_crlf_spans_reads():
    class Mock(object):
        def __init__(self):
            self.responses = [b'one', b' two\r', b'\nthree', b'\n', b'']

        def recv(self, size):
            return self.responses.pop(0)

    stream = StringIO()
    capture = []
    with settings(show('stdout'), host_string='host1', linewise=False, output_prefix=True):
        OutputLooper(Mock(), 'recv', stream, capture, None).loop()

    eq_(stream.getvalue(), '[host1] out: one two\n[host1] out: three\n')
    eq_(''.join(capture), 'one two\r\nthree\n')
