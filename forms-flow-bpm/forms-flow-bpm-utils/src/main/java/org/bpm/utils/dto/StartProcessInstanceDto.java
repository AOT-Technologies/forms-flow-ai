package org.bpm.utils.dto;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import lombok.Data;

import java.util.Map;

@Data
@JsonIgnoreProperties(ignoreUnknown = true)
public class StartProcessInstanceDto {
    /** The variables. */
    private Map<String, VariableValueDto> variables;
}
