[33m946cbd3[m[33m ([m[1;36mHEAD[m[33m -> [m[1;32mmain[m[33m, [m[1;31morigin/main[m[33m)[m Fix admin sidebar navigation
 templates/base.html | 295 [32m++++++++++++++++++++++++++++++++++++++++[m[31m------------[m
 1 file changed, 229 insertions(+), 66 deletions(-)
[33m4fc2b6d[m Fix Railway CSRF and production settings
 config/settings.py | 334 [32m++++++++++++++++++++++++++++++++++++++++[m[31m-------------[m
 1 file changed, 255 insertions(+), 79 deletions(-)
[33m678483c[m Fix Railway static files manifest error
 config/settings.py | 17 [32m++++++[m[31m-----------[m
 1 file changed, 6 insertions(+), 11 deletions(-)
[33m31a0882[m Fix duplicate financial report export views
 billing/views.py | 738 [32m+++++++++++++++++++++++++++++++++++++[m[31m------------------[m
 1 file changed, 500 insertions(+), 238 deletions(-)
[33ma48929b[m Add financial reports and CSV exports
 billing/urls.py                                   |     3 [32m+[m
 billing/views.py                                  |   268 [32m+[m[31m-[m
 complaints/urls.py                                |     8 [32m+[m
 complaints/views.py                               |    71 [32m+[m
 config/settings.py                                |     3 [32m+[m[31m-[m
 config/urls.py                                    |     3 [32m+[m
 dashboard/services.py                             |    10 [32m+[m[31m-[m
 dashboard/services.py.backup                      |   472 [32m+[m
 dashboard/urls.py                                 |     7 [32m+[m
 dashboard/views.py                                |    28 [32m+[m[31m-[m
 datasets/fixtures.json                            | 13452 [32m++++++++++++++++++++[m
 datasets/tickets_train.jsonl                      |  3564 [32m++++++[m
 maintenance/__init__.py                           |     0
 maintenance/admin.py                              |    39 [32m+[m
 maintenance/apps.py                               |     5 [32m+[m
 maintenance/management/__init__.py                |     0
 maintenance/management/commands/__init__.py       |     0
 maintenance/management/commands/import_tickets.py |   196 [32m+[m
 maintenance/migrations/0001_initial.py            |    34 [32m+[m
 maintenance/migrations/__init__.py                |     0
 maintenance/models.py                             |    50 [32m+[m
 maintenance/tests.py                              |     3 [32m+[m
 maintenance/urls.py                               |    13 [32m+[m
 maintenance/views.py                              |    98 [32m+[m
 society/admin.py                                  |    31 [32m+[m[31m-[m
 society/models.py                                 |    68 [32m+[m[31m-[m
 society/models.py.backup                          |    61 [32m+[m
 society/urls.py                                   |    15 [32m+[m
 society/views.py                                  |   344 [32m+[m[31m-[m
 templates/base.html                               |    28 [32m+[m
 templates/dashboard/admin_dashboard.html          |   332 [32m+[m[31m-[m
 templates/dashboard/reports.html                  |   293 [32m+[m
 templates/maintenance/dashboard.html              |   400 [32m+[m
 templates/society/manage_flats.html               |   153 [32m+[m
 templates/society/occupancy_analytics.html        |   300 [32m+[m
 templates/society/resident_directory.html         |   124 [32m+[m
 visitors/urls.py                                  |     7 [32m+[m
 visitors/views.py                                 |    72 [32m+[m
 38 files changed, 20482 insertions(+), 73 deletions(-)
