// script.js — Funções JavaScript auxiliares do RestauranteGestor.
// Este arquivo é carregado em todas as páginas através do base_dashboard.html.

/**
 * Busca o endereço automaticamente pelo CEP digitado.
 * Usa a API gratuita ViaCEP (viacep.com.br) para preencher os campos do formulário.
 */
function buscarCep() {
    // Pego o valor do campo CEP e removo os traços e espaços.
    const cep = document.getElementById('cep').value.replace(/\D/g, '');

    // Só busco se o CEP tiver exatamente 8 dígitos.
    if (cep.length !== 8) return;

    // Faço a requisição para a API do ViaCEP.
    fetch(`https://viacep.com.br/ws/${cep}/json/`)
        .then(response => response.json())
        .then(data => {
            // Se a API retornar erro, aviso o usuário.
            if (data.erro) {
                alert('CEP não encontrado. Verifique e tente novamente.');
                return;
            }

            // Preencho os campos do formulário com os dados retornados pela API.
            document.getElementById('logradouro').value = data.logradouro || '';
            document.getElementById('bairro').value     = data.bairro     || '';
            document.getElementById('cidade').value     = data.localidade || '';
            document.getElementById('estado').value     = data.uf         || '';
        })
        .catch(() => {
            // Se der qualquer erro de rede, aviso o usuário silenciosamente.
            console.warn('Não foi possível buscar o CEP no momento.');
        });
}

/**
 * Aplica máscara de CPF no campo enquanto o usuário digita.
 * Transforma "12345678901" em "123.456.789-01".
 */
function mascaraCpf(campo) {
    // Remove tudo que não for número.
    let valor = campo.value.replace(/\D/g, '');

    // Limito em 11 dígitos (tamanho máximo do CPF).
    valor = valor.substring(0, 11);

    // Aplico a formatação do CPF: 000.000.000-00
    valor = valor.replace(/(\d{3})(\d)/, '$1.$2');
    valor = valor.replace(/(\d{3})(\d)/, '$1.$2');
    valor = valor.replace(/(\d{3})(\d{1,2})$/, '$1-$2');

    campo.value = valor;
}

/**
 * Aplica máscara de celular no campo enquanto o usuário digita.
 * Transforma "11999998888" em "(11) 99999-8888".
 */
function mascaraCelular(campo) {
    let valor = campo.value.replace(/\D/g, '');

    valor = valor.substring(0, 11);

    // Formata como (XX) XXXXX-XXXX para celular ou (XX) XXXX-XXXX para fixo.
    if (valor.length > 10) {
        valor = valor.replace(/(\d{2})(\d{5})(\d{4})/, '($1) $2-$3');
    } else {
        valor = valor.replace(/(\d{2})(\d{4})(\d{4})/, '($1) $2-$3');
    }

    campo.value = valor;
}

/**
 * Aplica máscara de CEP no campo enquanto o usuário digita.
 * Transforma "12345678" em "12345-678".
 */
function mascaraCep(campo) {
    let valor = campo.value.replace(/\D/g, '');
    valor = valor.substring(0, 8);
    valor = valor.replace(/(\d{5})(\d)/, '$1-$2');
    campo.value = valor;

    // Se o CEP ficar completo, já disparo a busca automática.
    if (valor.replace('-', '').length === 8) {
        buscarCep();
    }
}

// Quando a página carrega, associo os eventos de máscara aos campos que existirem.
document.addEventListener('DOMContentLoaded', function () {
    const campoCpf     = document.getElementById('cpf');
    const campoCelular = document.getElementById('celular');
    const campoCep     = document.getElementById('cep');

    if (campoCpf)     campoCpf.addEventListener('input',     () => mascaraCpf(campoCpf));
    if (campoCelular) campoCelular.addEventListener('input', () => mascaraCelular(campoCelular));
    if (campoCep)     campoCep.addEventListener('input',     () => mascaraCep(campoCep));
});
