"""The help page. It is also the example feature: copy it to start a new card."""

from kit import html

TITLE = "Help"
ORDER = 99

BODY = """
<div class="card">
<h2>How to add a feature</h2>
<ol>
<li>Select a card in BACKLOG.md. Check that the cards in its "Needs" field are complete.</li>
<li>Make a module in kit/features/, for example kit/features/import_url.py.
    The page path is the module name with "_" changed to "-": /import-url.</li>
<li>In the module, give a TITLE and a function handle(request). The function returns html.page(...).</li>
<li>Put the logic in kit/core/ if other cards use it. Keep the page thin.</li>
<li>Keep the feature data in its own file with kit.core.store: data/&lt;slug&gt;.json.</li>
<li>Write tests in tests/test_&lt;slug&gt;.py. Use App.dispatch for the page and the fake agent for AI replies.</li>
<li>Run the tests: python -m unittest</li>
</ol>
</div>
<div class="card">
<h2>The request</h2>
<p>request.method, request.path, request.query (the URL values), request.form (the form values),
request.config (data_dir, library_dir, agent_command, agent_timeout).</p>
</div>
"""


def handle(request):
    return html.page(request, "Help", BODY)
