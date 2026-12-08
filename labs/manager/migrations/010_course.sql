-- The course a class follows (#832): fixed when the class is created, never edited.

alter table learning_factory.cohorts
    add column course text not null default 'multi-engineering'
    check (course in ('multi-engineering', 'java'));
