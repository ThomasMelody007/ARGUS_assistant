import unittest
from argus_assistant.github_public import repository_name,parse_repository,PublicGitHubClient

class GitHubPublicTests(unittest.TestCase):
    def test_input_and_public_metadata(self):
        self.assertEqual(repository_name("https://github.com/octocat/Hello-World.git"),"octocat/Hello-World")
        data={"full_name":"octocat/Hello-World","private":False,"default_branch":"main","stargazers_count":3,"forks_count":2,"open_issues_count":1,"archived":False,"pushed_at":"2026-01-01T00:00:00Z"}
        result=parse_repository(data,"OCTOCAT/hello-world")
        self.assertEqual(result.branch,"main")
        self.assertEqual(result.open_items,1)
        self.assertEqual(result.pushed_at,"2026-01-01T00:00:00+00:00")
        with self.assertRaises(ValueError):parse_repository({**data,"private":True},"octocat/Hello-World")
        with self.assertRaises(ValueError):parse_repository(data,"other/repo")
        with self.assertRaises(PermissionError):PublicGitHubClient().fetch("octocat/Hello-World")
    def test_reject_nonrepo_and_external_destinations(self):
        for invalid in ("https://github.com.evil.example/a/b","https://user@github.com/a/b","https://github.com/a/b/issues","https://github.com/a/b?token=secret","a/..","a/b/c"):
            with self.assertRaises(ValueError):repository_name(invalid)
