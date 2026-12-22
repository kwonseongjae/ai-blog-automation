import subprocess
import unittest
from unittest.mock import patch

from automation import learning_blog


class ProfileRefreshTests(unittest.TestCase):
    def test_starts_profile_workflow(self):
        with patch.object(learning_blog.subprocess, 'run') as run:
            self.assertIsNone(learning_blog.refresh_profile())
        command = run.call_args.args[0]
        self.assertTrue(command[0].endswith('gh'))
        self.assertEqual(command[1:], ['workflow', 'run', 'learning-blog.yml', '-R', 'kwonseongjae/kwonseongjae'])

    def test_failure_is_returned_not_raised(self):
        for error in (FileNotFoundError('gh'), subprocess.TimeoutExpired('gh', 30), subprocess.CalledProcessError(1, 'gh')):
            with self.subTest(error=error), patch.object(learning_blog.subprocess, 'run', side_effect=error):
                self.assertEqual(learning_blog.refresh_profile(), type(error).__name__)


if __name__ == '__main__':
    unittest.main()
