-- How a class signs in (#833): with a numeric ID or with a username; fixed when the class is created.

alter table learning_factory.cohorts
    add column signin text not null default 'id'
    check (signin in ('id', 'username'));
