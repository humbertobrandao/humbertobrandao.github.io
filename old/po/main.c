/* 
 * File:   main.c
 * Author: humberto
 *
 * Created on 1 de Setembro de 2011, 19:46
 */

#include <stdio.h>
#include <stdlib.h>
#include "glpk.h"

/*
 * 
 */
int main(int argc, char** argv) {
    glp_prob *lp;
    lp = glp_create_prob();
    
    glp_set_prob_name(lp,"Fabrica");
    glp_set_obj_dir(lp,GLP_MAX);
    
    glp_add_cols(lp,2);
    glp_set_col_name(lp, 1, "soldados");
    glp_set_col_name(lp, 2, "trens");
    
    glp_set_obj_coef(lp, 1, 3.0);
    glp_set_obj_coef(lp, 2, 2.0);
    
    glp_set_col_bnds(lp, 1, GLP_DB, 0.0, 40.0);
    glp_set_col_bnds(lp, 2, GLP_LO, 0.0, 0.0);
    
    glp_add_rows(lp, 2);
    glp_set_row_name(lp, 1, "carpintaria");
    glp_set_row_name(lp, 2, "acabamento");
    glp_set_row_bnds(lp, 1, GLP_UP, 0.0, 80.0);
    glp_set_row_bnds(lp, 2, GLP_UP, 0.0, 100.0);
    
    int l_index[1+4];
    int c_index[1+4];
    double coefficient[1+4];
    
    l_index[1] = 1; c_index[1] = 1; coefficient[1] = 1;
    l_index[2] = 1; c_index[2] = 2; coefficient[2] = 1;
    l_index[3] = 2; c_index[3] = 1; coefficient[3] = 2;
    l_index[4] = 2; c_index[4] = 2; coefficient[4] = 1;
    
    glp_load_matrix(lp, 4, l_index, c_index, coefficient);
    
    glp_simplex(lp, NULL);
    
    double z = glp_get_obj_val(lp);
    double x1 = glp_get_col_prim(lp, 1);
    double x2 = glp_get_col_prim(lp, 2);
    
    printf("Valor da f.o.: %f\n", z);
    printf("x1 = %f\n", x1);
    printf("x2 = %f\n", x2);
    
    glp_delete_prob(lp);
    return (EXIT_SUCCESS);
}

