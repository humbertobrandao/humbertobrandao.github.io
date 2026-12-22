#include <iostream>
using namespace std;

//funcao que apenas escreve as opcoes na tela
void escreverOpcoes(){
   cout << "\n\n1 - Inserir uma nota de prova;" << endl;
   cout << "2 - Calcular a media de todas as provas" << endl;
   cout << "3 - Sair do sistema;" << endl;    
   cout << "Digite sua escolha...;" << endl;         
}

int main(){
    int opcao; //opcao digitada pelo usuario
    int somatorio; //quarda o somatorio de todas as notas
    int provas; //guarda a quantidade de provas
    int nota; //guarda a ultima nota digitada

    //inicializando variaveis
    somatorio = 0; 
    provas = 0;
    
    //escrevendo as opcoes do usuario na tela
    escreverOpcoes();
    
    //lendo a opcao do teclado
    cin >> opcao;
    
    //enquanto o usuario nao pedir pra sair do sistema (opcao 3), faça
    while( opcao != 3 ){
        //se a opcao digitada foi a 1
        if(opcao == 1){
           cout << "Digite a nota" << endl;
           cin >> nota;
           provas++;
           somatorio+=nota;
        }
        //se a opcao digitada foi a 2
        else if( opcao == 2 ){
           cout << "A media eh " << (double)somatorio/provas;
        }
        //se a opcao digitada nao eh contemplada nas opcoes
        else if ( opcao != 3){
           cout << "Opcao invalida" endl;    
        }
        
        //escrevendo as opcoes do usuario na tela
        escreverOpcoes();
    
        //lendo a opcao do teclado
        cin >> opcao;
    };
    
    return 0;
}
