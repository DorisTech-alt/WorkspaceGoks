import unittest

from academy_sql import execute_student_query


class AcademySqlSandboxTests(unittest.TestCase):
    def test_select_and_filter_sample_data(self):
        result = execute_student_query("SELECT employee_name FROM employees WHERE city = 'Lagos' ORDER BY employee_name")
        self.assertEqual([row[0] for row in result["rows"]], ["Ada", "Ife", "Mira"])

    def test_grouped_aggregate_and_join(self):
        result = execute_student_query(
            "SELECT employees.department, COUNT(sales.sale_id) AS sales_count "
            "FROM employees JOIN sales ON employees.employee_id = sales.employee_id "
            "GROUP BY employees.department ORDER BY employees.department"
        )
        self.assertEqual(len(result["rows"]), 3)

    def test_blocks_write_statements_and_schema_access(self):
        for query in (
            "DELETE FROM employees",
            "UPDATE employees SET salary = 0",
            "INSERT INTO employees VALUES (9,'X','X','X',0)",
            "DROP TABLE employees",
            "PRAGMA table_info(employees)",
            "SELECT name FROM sqlite_master",
            "ATTACH DATABASE ':memory:' AS other",
        ):
            with self.subTest(query=query), self.assertRaises(ValueError):
                execute_student_query(query)

    def test_blocks_multiple_statements_and_unknown_functions(self):
        with self.assertRaises(ValueError):
            execute_student_query("SELECT 1; SELECT 2")
        with self.assertRaises(ValueError):
            execute_student_query("SELECT load_extension('anything') FROM employees")

    def test_requires_query_and_limits_query_length(self):
        with self.assertRaises(ValueError):
            execute_student_query(" ")
        with self.assertRaises(ValueError):
            execute_student_query("SELECT " + ("1 " * 3000))

    def test_caps_returned_rows(self):
        result = execute_student_query(
            "WITH RECURSIVE nums(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM nums WHERE x < 150) SELECT x FROM nums"
        )
        self.assertEqual(result["row_count"], 100)
        self.assertTrue(result["truncated"])


if __name__ == "__main__":
    unittest.main()
