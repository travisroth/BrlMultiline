# Build customizations
# Change this file instead of sconstruct or manifest files, whenever possible.

from site_scons.site_tools.NVDATool.typings import AddonInfo, BrailleTables, SymbolDictionaries, SpeechDictionaries

# Since some strings in `addon_info` are translatable,
# we need to include them in the .po files.
# Gettext recognizes only strings given as parameters to the `_` function.
# To avoid initializing translations in this module we simply import a "fake" `_` function
# which returns whatever is given to it as an argument.
from site_scons.site_tools.NVDATool.utils import _

# Add-on information variables
addon_info = AddonInfo(
	# add-on Name/identifier, internal for NVDA
	addon_name="BrlMultiline",
	# Add-on summary/title, usually the user visible name of the add-on
	# Translators: Summary/title for this add-on
	# to be shown on installation and add-on information found in add-on store
	addon_summary=_("BrlMultiline: Enhanced Multiline Braille support for NVDA"),
	# Add-on description
	# Translators: Long description to be shown for this add-on on add-on information from add-on store
	addon_description=_("""
	Proof of concept multiline Braille support. It allows Braille to fill a multiline display across objects, such as multiple links and paragraphs of a web page.
	It has spatial layouts for tables, lists and trees.
	Includes a custom Humanware Monarch Braille display driver that supports drawing, and 8 and 10 rows, as well as providing individual names for every key.
	Provides a virtual Braille display driver to allow running multiple displays at once.
	"""),
	# version
	addon_version="2026.3.4",
	# Brief changelog for this version
	# Translators: what's new content for the add-on version to be shown in the add-on store
	addon_changelog=_(
		"""Optimized table layout processing, expanded single line table row support to list views and Excel, added multi-line support to the Review cursor and terminal windows.""",
	),
	# Author(s)
	addon_author="Travis Roth <travis@travisroth.com>",
	# URL for the add-on documentation support
	addon_url=None,
	# URL for the add-on repository where the source code can be found
	addon_sourceURL="https://github.com/travisroth/BrlMultiline",
	# Documentation file name
	addon_docFileName="readme.html",
	# Minimum NVDA version supported (e.g. "2019.3.0", minor version is optional)
	# 2026.3 is required for the braille package refactor (braille.buffers, braille.regions),
	# which split source/braille.py into a package in commit 54ccd097f on 2026-06-22.
	# That is after both the 2026.1 release and the 2026.2 branch point, so the package
	# first ships in 2026.3 and is currently only available in alpha snapshots.
	# Multi row display support (DisplayDimensions, numRows/numCols) is older, from 2026.1.
	addon_minimumNVDAVersion="2026.3.0",
	# Last NVDA version supported/tested (e.g. "2024.4.0", ideally more recent than minimum version)
	addon_lastTestedNVDAVersion="2027.1.0",
	# Add-on update channel (default is None, denoting stable releases,
	# and for development releases, use "dev".)
	# Do not change unless you know what you are doing!
	addon_updateChannel=None,
	# Add-on license such as GPL 2
	addon_license="GPL 2",
	# URL for the license document the ad-on is licensed under
	addon_licenseURL="https://www.gnu.org/licenses/old-licenses/gpl-2.0.html",
)

# Define the python files that are the sources of your add-on.
# You can either list every file (using ""/") as a path separator,
# or use glob expressions.
# For example to include all files with a ".py" extension from the "globalPlugins" dir of your add-on
# the list can be written as follows:
# pythonSources = ["addon/globalPlugins/*.py"]
# For more information on SCons Glob expressions please take a look at:
# https://scons.org/doc/production/HTML/scons-user/apd.html
pythonSources: list[str] = [
	"addon/globalPlugins/brlMultiline/*.py",
	"addon/brailleDisplayDrivers/brlMultilineVirtual/*.py",
	"addon/brailleDisplayDrivers/brlMultilineMonarch/*.py",
	# One application module, for the one application whose tables cannot be read without
	# knowing something about it. See `addon/appModules/excel.py`.
	"addon/appModules/*.py",
	# Writes the empty braille substitutions file the tables include. See `addon/installTasks.py`.
	"addon/installTasks.py",
]

# Files that contain strings for translation. Usually your python sources
i18nSources: list[str] = pythonSources + ["buildVars.py"]

# Files that will be ignored when building the nvda-addon file
# Paths are relative to the addon directory, not to the root directory of your addon sources.
# You can either list every file (using ""/") as a path separator,
# or use glob expressions.
# The unit tests import modules from the add-on directly, which leaves compiled bytecode
# behind in the source tree. It must not be shipped.
# Nor the reader's braille substitutions and personal tables, which the add-on writes into its own
# brailleTables folder while it runs: a developer's own would ship to everyone. Installing writes
# an empty substitutions file, and makes the personal tables again from the reader's list.
excludedFiles: list[str] = [
	"**/__pycache__",
	"brailleTables/brlMultiline-user*",
	"brailleTables/*-brlMultiline-personal.utb",
]

# Base language for the NVDA add-on
# If your add-on is written in a language other than english, modify this variable.
# For example, set baseLanguage to "es" if your add-on is primarily written in spanish.
# You must also edit .gitignore file to specify base language files to be ignored.
baseLanguage: str = "en"

# Markdown extensions for add-on documentation
# Most add-ons do not require additional Markdown extensions.
# If you need to add support for markup such as tables, fill out the below list.
# Extensions string must be of the form "markdown.extensions.extensionName"
# e.g. "markdown.extensions.tables" to add tables.
markdownExtensions: list[str] = []

# Custom braille translation tables
# If your add-on includes custom braille tables (most will not), fill out this dictionary.
# Each key is a dictionary named according to braille table file name,
# with keys inside recording the following attributes:
# displayName (name of the table shown to users and translatable),
# contracted (contracted (True) or uncontracted (False) braille code),
# output (shown in output table list),
# input (shown in input table list).
# These are NVDA's own tables with rules for the characters they leave undefined, written by
# tools/makeBrailleTables.py. Output only: braille input is the stock table's business.
brailleTables: BrailleTables = {
	"en-us-g2-brlMultiline.utb": {
		# Translators: name of a braille table in NVDA's braille settings.
		"displayName": _("English (U.S.) grade 2 with symbol names (BrlMultiline)"),
		"contracted": True,
		"output": True,
		"input": False,
	},
	"en-us-comp8-ext-brlMultiline.utb": {
		# Translators: name of a braille table in NVDA's braille settings.
		"displayName": _("English (U.S.) 8 dot computer braille with symbol names (BrlMultiline)"),
		"contracted": False,
		"output": True,
		"input": False,
	},
	# No commas in these names: the manifest is written unquoted, a comma makes the value a list,
	# and NVDA then refuses the whole manifest and loads none of the add-on.
	"en-ueb-g1-brlMultiline.utb": {
		# Translators: name of a braille table in NVDA's braille settings.
		"displayName": _("Unified English Braille Code grade 1 with symbol names (BrlMultiline)"),
		"contracted": False,
		"output": True,
		"input": False,
	},
	"en-ueb-g2-brlMultiline.utb": {
		# Translators: name of a braille table in NVDA's braille settings.
		"displayName": _("Unified English Braille Code grade 2 with symbol names (BrlMultiline)"),
		"contracted": True,
		"output": True,
		"input": False,
	},
	"en-us-g1-brlMultiline.utb": {
		# Translators: name of a braille table in NVDA's braille settings.
		"displayName": _("English (U.S.) grade 1 with symbol names (BrlMultiline)"),
		"contracted": False,
		"output": True,
		"input": False,
	},
	"en-us-comp6-brlMultiline.utb": {
		# Translators: name of a braille table in NVDA's braille settings.
		"displayName": _("English (U.S.) 6 dot computer braille with symbol names (BrlMultiline)"),
		"contracted": False,
		"output": True,
		"input": False,
	},
}

# Custom speech symbol dictionaries
# Symbol dictionary files reside in the locale folder, e.g. `locale\en`, and are named `symbols-<name>.dic`.
# If your add-on includes custom speech symbol dictionaries (most will not), fill out this dictionary.
# Each key is the name of the dictionary,
# with keys inside recording the following attributes:
# displayName (name of the speech dictionary shown to users and translatable),
# mandatory (True when always enabled, False when not).
symbolDictionaries: SymbolDictionaries = {}

# Custom speech dictionaries (distinct from symbol dictionaries above)
# Speech dictionary files reside in the speechDicts folder and are named `name.dic`.
# If your add-on includes custom speech (pronunciation) dictionaries (most will not), fill out this dictionary.
# Each key is the name of the dictionary,
# with keys inside recording the following attributes:
# displayName (name of the speech dictionary shown to users and translatable),
# mandatory (True when always enabled, False when not).
speechDictionaries: SpeechDictionaries = {}
