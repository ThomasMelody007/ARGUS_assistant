import base64
import json
import unittest
from unittest.mock import patch
from argus_assistant.local_vision import LocalVision

class VisionTests(unittest.TestCase):
    def test_approval_local_model_and_image_payload(self):
        png=b"\x89PNG\r\n\x1a\nfixture"
        client=LocalVision()
        with patch.object(client,"models",return_value=["fixture"]),patch.object(client,"_connection") as connect:
            with self.assertRaises(PermissionError):client.analyse("fixture",png,"Read")
            connect.assert_not_called()
            with self.assertRaises(ValueError):client.analyse("fixture",b"not png","Read",True)
            response=connect.return_value.getresponse.return_value
            response.status=200
            response.read.return_value=json.dumps({"done":True,"message":{"content":"Fixture text"}}).encode()
            self.assertEqual(client.analyse("fixture",png,"Read",True),"Fixture text")
            method,path=connect.return_value.request.call_args.args
            self.assertEqual((method,path),("POST","/api/chat"))
            body=json.loads(connect.return_value.request.call_args.kwargs["body"])
            self.assertEqual(base64.b64decode(body["messages"][0]["images"][0]),png)
            self.assertFalse(body["stream"])
            connect.return_value.close.assert_called_once()
