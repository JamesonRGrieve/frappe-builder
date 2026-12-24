# Copyright (c) 2024, Frappe Technologies Pvt Ltd and Contributors
# See license.txt

import os
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from builder.utils import get_template_assets_folder_path


class TestBlockTemplate(IntegrationTestCase):
	def make_file(self, file_name, is_private=0):
		return frappe.get_doc(
			{"doctype": "File", "file_name": file_name, "content": frappe.generate_hash(), "is_private": is_private}
		).insert()

	def make_template(self, preview, name=None):
		return frappe.get_doc(
			{
				"doctype": "Block Template",
				"template_name": name or f"test-{frappe.generate_hash(length=8)}",
				"category": "Basic",
				"preview": preview,
				"block": "{}",
			}
		)

	def assets_folder(self, name):
		return os.path.join(frappe.get_app_path("builder"), "www", "builder_assets", name)

	def test_nothing_is_written_to_the_app_outside_developer_mode(self):
		image = self.make_file("preview.png")
		with patch.dict(frappe.conf, {"developer_mode": 0}):
			template = self.make_template(image.file_url).insert()
			self.assertFalse(os.path.exists(self.assets_folder(template.name)))
			self.assertEqual(template.preview, image.file_url)
			template.delete()

	def test_only_public_images_are_exported(self):
		with (
			patch.dict(frappe.conf, {"developer_mode": 1}),
			patch("builder.builder.doctype.block_template.block_template.export_to_files"),
		):
			for file_name, is_private in (("notes.txt", 0), ("preview.png", 1)):
				with self.subTest(file_name=file_name):
					template = self.make_template(self.make_file(file_name, is_private).file_url)
					self.assertRaises(frappe.ValidationError, template.insert)

			template = self.make_template(self.make_file("preview.png").file_url).insert()
			self.assertEqual(len(os.listdir(self.assets_folder(template.name))), 1)
			template.delete()
			self.assertFalse(os.path.exists(self.assets_folder(template.name)))

	def test_assets_folder_stays_inside_builder_assets(self):
		for name in ("..", "../other", "/tmp/other"):
			with self.subTest(name=name):
				self.assertRaises(
					frappe.ValidationError, get_template_assets_folder_path, frappe._dict(name=name), "builder"
				)
