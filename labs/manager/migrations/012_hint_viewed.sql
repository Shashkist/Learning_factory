-- The first time a student opened a task's hint (#834): null until then, never moved.

alter table learning_factory.task_results add column hint_viewed_at timestamptz;
