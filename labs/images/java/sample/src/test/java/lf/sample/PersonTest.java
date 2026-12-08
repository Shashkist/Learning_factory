package lf.sample;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.util.List;
import org.hibernate.SessionFactory;
import org.hibernate.cfg.Configuration;
import org.junit.jupiter.api.Test;

class PersonTest {
    @Test
    void savedPersonComesBackFromH2() {
        try (SessionFactory sf = new Configuration()
                .addAnnotatedClass(Person.class)
                .setProperty("hibernate.connection.url", "jdbc:h2:mem:exam;DB_CLOSE_DELAY=-1")
                .setProperty("hibernate.connection.driver_class", "org.h2.Driver")
                .setProperty("hibernate.hbm2ddl.auto", "create-drop")
                .buildSessionFactory()) {
            sf.inTransaction(s -> s.persist(new Person("Dana")));
            List<Person> all = sf.fromSession(
                    s -> s.createQuery("from Person", Person.class).getResultList());
            assertEquals(1, all.size());
            assertEquals("Dana", all.get(0).getName());
        }
    }
}
