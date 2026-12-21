# GitHub and Zenodo maintenance release

The scientific baseline is GitHub tag `v1.1.0`, software DOI
`10.5281/zenodo.22790560`, and dataset DOI `10.5281/zenodo.22790673`.
The planned software release `v1.1.1` retains the published dataset.

After Lorenzo approves the local changes and validation, commit and push the
maintenance changes and create a GitHub release from an annotated `v1.1.1`
tag. Confirm that GitHub integration archives that release as a new version of
the existing Zenodo software record. Record its version-specific DOI before
updating the manuscript Data Availability statement.

In the existing v1.1.0 software record, change the related identifier with
relation `isSupplementedBy` from `10.5281/zenodo.21640789` to
`10.5281/zenodo.22790673`. In the dataset record, add relation
`isSupplementTo` for software DOI `10.5281/zenodo.22790560`, correct the author
fields to given name Lorenzo and family name Gambadori, and identify its
version as 1.1.0. For the new v1.1.1 software record, link the existing dataset
with `isSupplementedBy`. If desired, add its new version DOI as an additional
`isSupplementTo` relation on the dataset.

These are metadata and a new software version. Do not overwrite existing
record files or create a dataset version when the scientific contents are
unchanged. Final publication and metadata updates require Lorenzo's approval.
